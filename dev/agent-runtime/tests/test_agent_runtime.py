import importlib.util
import json
import os
import sys
import tempfile
import unittest
import uuid
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "agent_runtime.py"


def load_agent_runtime(root: Path):
    module_name = f"agent_runtime_test_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(module_name, SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    original_env = os.environ.copy()
    os.environ.update(
        {
            "SELFOPS_AGENT_RUNTIME_ROOT": str(root),
            "SELFOPS_AGENT_RUNTIME_REGISTRY": str(root / "registry"),
            "SELFOPS_AGENT_RUNTIME_STATE": str(root / ".state"),
            "SELFOPS_AGENT_RUNTIME_CACHE": str(root / ".agents"),
        }
    )
    try:
        spec.loader.exec_module(module)
    finally:
        os.environ.clear()
        os.environ.update(original_env)
    return module_name, module


class AgentRuntimeProjectsPathTest(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name)
        (self.root / "registry").mkdir(parents=True)
        (self.root / "materialized" / "skills" / "contrib-workflow").mkdir(parents=True)
        (self.root / "materialized" / "skills" / "contrib-workflow" / "SKILL.md").write_text(
            "# test skill\n",
            encoding="utf-8",
        )
        (self.root / "registry" / "skills.toml").write_text(
            '[skills.contrib-workflow]\nsource = { type = "owned" }\n',
            encoding="utf-8",
        )

        self.project_root = self.root / "workspace" / "SelfOps"
        self.project_root.mkdir(parents=True)
        self.projects_path = self.root / "projects.toml"
        self.projects_path.write_text(
            f'''[projects."{self.project_root}"]\nagents = ["agents"]\nbundles = []\ninclude = ["contrib-workflow"]\nexclude = []\n''',
            encoding="utf-8",
        )

        self.module_name, self.agent_runtime = load_agent_runtime(self.root)

    def tearDown(self):
        sys.modules.pop(self.module_name, None)
        self.tmpdir.cleanup()

    def run_apply(self, force=True):
        return self.agent_runtime.apply_plan(force=force, projects_path=self.projects_path)

    def empty_selection(self):
        self.projects_path.write_text(self.projects_path.read_text().replace('["contrib-workflow"]', '[]'))

    def test_force_preserves_unmanaged_entries(self):
        root = self.project_root / ".agents/skills"
        root.mkdir(parents=True)
        (root / "contrib-workflow").mkdir()
        (root / "plugin").mkdir()
        (root / "plugin/SKILL.md").write_text("mine")
        (root / "broken").symlink_to("missing")
        result = self.run_apply()
        self.assertEqual(len(result["protected"]), 3)
        self.assertFalse(result["applied"])
        self.assertEqual((root / "plugin/SKILL.md").read_text(), "mine")
        self.assertTrue((root / "contrib-workflow").is_dir())
        self.assertTrue((root / "broken").is_symlink())

    def test_verified_cleanup_requires_force(self):
        self.run_apply()
        self.empty_selection()
        self.assertEqual(self.run_apply(False)["warned"][0]["type"], "remove_path")
        self.assertEqual(self.run_apply()["applied"][0]["type"], "remove_path")
        self.assertFalse((self.project_root / ".agents/skills/contrib-workflow").is_symlink())

    def test_recreated_link_is_not_adopted(self):
        self.run_apply()
        link = self.project_root / ".agents/skills/contrib-workflow"
        other = link.with_name("other")
        other.symlink_to(link.readlink())
        other.replace(link)
        self.empty_selection()
        self.assertEqual(len(self.run_apply()["protected"]), 1)
        self.assertTrue(link.is_symlink())

    def test_different_manifest_does_not_own_links(self):
        self.run_apply()
        self.empty_selection()
        other = self.root / "other.toml"
        other.write_text(self.projects_path.read_text())
        self.assertEqual(len(self.agent_runtime.plan(other)["protected"]), 1)

    def test_shared_directory_combines_requests(self):
        self.projects_path.write_text(self.projects_path.read_text().replace(
            '["agents"]', '["agents", "agy"]'))
        self.assertEqual(len(self.run_apply()["applied"]), 1)
        with self.projects_path.open("a") as f:
            f.write(f'[projects."{self.project_root}".agent_overrides.agy]\ninclude = []\n')
        self.assertFalse(self.run_apply()["applied"])

    def test_update_and_recheck(self):
        self.run_apply()
        runtime = self.agent_runtime
        registry = self.root / "registry/skills.toml"
        registry.write_text(registry.read_text() + 'materialized_path = "new"\n')
        new = self.root / "new"
        new.mkdir()
        (new / "SKILL.md").touch()
        self.assertEqual(self.run_apply()["applied"][0]["type"], "update_link")
        self.empty_selection()
        action = runtime.plan(self.projects_path)["actions"][0]
        path = Path(action["path"])
        path.unlink()
        path.write_text("external")
        with self.assertRaises(RuntimeError):
            runtime.reconcile_link(action, runtime.read_owners(), self.projects_path)
        self.assertEqual(path.read_text(), "external")

    def test_copy_cannot_remove_runtime_directory(self):
        with self.assertRaises(RuntimeError):
            self.agent_runtime.copy_tree(self.root / "registry", self.project_root)
        self.assertTrue(self.project_root.exists())

    def test_public_cache_requires_matching_pin(self):
        runtime = self.agent_runtime
        dest = runtime.CACHE_DIR / "skills/example"
        dest.mkdir(parents=True)
        (dest / "SKILL.md").write_text("# example")
        def check(spec):
            return runtime.source_sync_action("example", {"source": {"type": "public", "spec": spec}})
        self.assertIsNone(check("org/repo"))
        self.assertIsNotNone(check("org/repo#v2"))
        lock = self.root / "skills-lock.json"
        lock.write_text(json.dumps({"skills": {"example": {
            "source": "org/repo", "ref": "v1", "commit": "abc",
        }}}))
        self.assertIsNone(check("org/repo#v1"))
        self.assertIsNotNone(check("org/repo#v2"))
        self.assertIsNotNone(check("other/repo#v1"))
        lock.write_text("invalid")
        with self.assertRaises(SystemExit):
            check("org/repo#v1")

    def test_plan_uses_custom_projects_file(self):
        result = self.agent_runtime.plan(projects_path=self.projects_path)

        self.assertEqual(list(result["desired"].keys()), [str(self.project_root)])
        action = next(
            action for action in result["actions"] if action["type"] == "create_link"
        )
        self.assertEqual(
            action["path"],
            str(self.project_root / ".agents" / "skills" / "contrib-workflow"),
        )

    def test_apply_creates_agents_skill_symlink(self):
        self.agent_runtime.apply_plan(force=True, projects_path=self.projects_path)

        link_path = self.project_root / ".agents" / "skills" / "contrib-workflow"
        self.assertTrue(link_path.is_symlink())
        self.assertEqual(
            link_path.resolve(),
            self.root / "materialized" / "skills" / "contrib-workflow",
        )

    def test_rejects_relative_projects_path(self):
        with self.assertRaises(SystemExit):
            self.agent_runtime.plan(projects_path="projects.toml")

    def test_antigravity_global_and_project_skill_paths(self):
        self.assertEqual(
            self.agent_runtime.target_path("@global", "agy"),
            Path.home() / ".gemini" / "config" / "skills",
        )
        self.assertEqual(
            self.agent_runtime.target_path(str(self.project_root), "agy"),
            self.project_root / ".agents" / "skills",
        )

    def test_antigravity_mirrors_shared_agents_override(self):
        skills = {"bundles": [], "include": ["contrib-workflow"], "exclude": []}
        project = {"include": ["ignored"], "agent_overrides": {"agents": skills}}
        self.assertEqual(
            self.agent_runtime.desired_skills_for_agent(
                {"skills": {"contrib-workflow": {} }}, project, "agy"
            ),
            ["contrib-workflow"],
        )

    def test_invocation_policy_writes_claude_and_codex_metadata(self):
        skill = self.root / "materialized" / "skills" / "contrib-workflow"
        (skill / "SKILL.md").write_text("---\nname: test\n---\n", encoding="utf-8")
        self.agent_runtime.apply_invocation_policy(
            "contrib-workflow", {"source": {"type": "owned"}, "model_invocable": False}
        )
        self.assertIn("disable-model-invocation: true", (skill / "SKILL.md").read_text())
        self.assertIn("allow_implicit_invocation: false", (skill / "agents" / "openai.yaml").read_text())

    def test_manual_public_skill_is_scoped_to_manifest(self):
        with (self.root / "registry/skills.toml").open("a") as f:
            f.write('[skills.example]\nsource = { type = "public", spec = "org/repo" }\n')
        self.projects_path.write_text('manual_public_skills = ["example"]\n')
        catalog, _ = self.agent_runtime.load_registry(self.projects_path)
        self.assertFalse(catalog["skills"]["example"]["model_invocable"])
        self.projects_path.write_text("")
        catalog, _ = self.agent_runtime.load_registry(self.projects_path)
        self.assertNotIn("model_invocable", catalog["skills"]["example"])
        self.projects_path.write_text('manual_public_skills = ["contrib-workflow"]\n')
        with self.assertRaises(SystemExit):
            self.agent_runtime.load_registry(self.projects_path)

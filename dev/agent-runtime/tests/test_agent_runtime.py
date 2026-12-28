import importlib.util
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

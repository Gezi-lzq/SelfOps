#!/usr/bin/env python3
"""SelfOps agent runtime reconciler.

The registry is intentionally small:
- skills.toml defines skills and bundles
- projects.toml defines project -> agents -> desired skills
- mise.toml owns tool installation and task entrypoints

scan observes concrete project-target-skill facts.
plan expands bundles and computes skill-level actions.
apply syncs sources and reconciles target directories.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


# ── ANSI colors ──

def _supports_color() -> bool:
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()

_COLOR = _supports_color()

def _c(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if _COLOR else text

def dim(t: str) -> str: return _c("2", t)
def bold(t: str) -> str: return _c("1", t)
def green(t: str) -> str: return _c("32", t)
def red(t: str) -> str: return _c("31", t)
def yellow(t: str) -> str: return _c("33", t)
def cyan(t: str) -> str: return _c("36", t)
def magenta(t: str) -> str: return _c("35", t)
def blue(t: str) -> str: return _c("34", t)

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    try:
        import tomli as tomllib
    except ModuleNotFoundError:
        print("Python 3.11+ or tomli is required", file=sys.stderr)
        sys.exit(2)


ROOT = Path(os.environ.get("SELFOPS_AGENT_RUNTIME_ROOT", Path(__file__).resolve().parents[1])).resolve()
REGISTRY_DIR = Path(os.environ.get("SELFOPS_AGENT_RUNTIME_REGISTRY", ROOT / "registry")).resolve()
STATE_DIR = Path(os.environ.get("SELFOPS_AGENT_RUNTIME_STATE", ROOT / ".state")).resolve()
CACHE_DIR = Path(os.environ.get("SELFOPS_AGENT_RUNTIME_CACHE", ROOT / ".agents")).resolve()
SKILLS_PATH = REGISTRY_DIR / "skills.toml"
PROJECTS_PATH = REGISTRY_DIR / "projects.toml"
SCAN_PATH = STATE_DIR / "scan.json"
PLAN_PATH = STATE_DIR / "plan.json"
OWNERS = STATE_DIR / "links.json"
APPLY_LOG_PATH = STATE_DIR / "apply-log.jsonl"


@dataclass(frozen=True)
class Action:
    type: str
    skill: str | None = None
    project: str | None = None
    agent: str | None = None
    path: str | None = None
    points_to: str | None = None
    source: dict[str, Any] | None = None
    reason: str | None = None

    def as_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"type": self.type}
        for key in ("skill", "project", "agent", "path", "points_to", "source", "reason"):
            value = getattr(self, key)
            if value is not None:
                data[key] = value
        return data


def fail(message: str, code: int = 1) -> None:
    print(f"error: {message}", file=sys.stderr)
    sys.exit(code)


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def ensure_state_dir() -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)


def read_toml(path: Path) -> dict[str, Any]:
    if not path.exists():
        fail(f"missing config: {path}")
    with path.open("rb") as fh:
        return tomllib.load(fh)


def resolve_projects_path(projects_path: str | Path | None = None) -> Path:
    if projects_path is None:
        return PROJECTS_PATH
    path = Path(projects_path).expanduser()
    if not path.is_absolute():
        fail(f"projects path must be absolute: {projects_path}")
    resolved = path.resolve()
    if not resolved.exists():
        fail(f"missing config: {resolved}")
    return resolved


def load_registry(projects_path: str | Path | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    catalog = read_toml(SKILLS_PATH)
    projects = read_toml(resolve_projects_path(projects_path))
    # Machine preferences may change cached public copies, never tracked skill sources.
    for name in projects.get("manual_public_skills", []):
        skill = catalog.get("skills", {}).get(name)
        if not skill or skill.get("source", {}).get("type") != "public":
            fail(f"manual_public_skills requires a public skill: {name}")
        skill["model_invocable"] = False
    return catalog, projects


def resolve_repo_path(raw: str) -> Path:
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = ROOT / path
    return path.resolve()


def target_path(project: str, agent: str) -> Path:
    """Return the skill directory read by an agent.

    Antigravity uses Gemini's config tree for user-wide skills and the
    project-wide .agents convention.
    """
    if project == "@global":
        if agent == "agy":
            return Path.home() / ".gemini" / "config" / "skills"
        return Path.home() / f".{agent}" / "skills"
    project_root = Path(project).expanduser().resolve()
    if agent == "agy":
        return project_root / ".agents" / "skills"
    return project_root / f".{agent}" / "skills"


def is_skill_entry(path: Path) -> bool:
    if path.is_symlink():
        return True  # include broken symlinks so plan can remove them
    return path.is_dir() and (path / "SKILL.md").exists()


AGENTS = ("kiro", "claude", "codex", "gemini", "agy")


def scan_project(project_name: str, agents: list[str]) -> dict[str, Any]:
    """Scan a single project's agent skill directories."""
    project_state: dict[str, Any] = {"agents": {}}
    for agent in agents:
        root = target_path(project_name, agent)
        skills: dict[str, Any] = {}
        if root.is_dir():
            for child in sorted(root.iterdir()):
                if not is_skill_entry(child):
                    continue
                kind = "symlink" if child.is_symlink() else "directory"
                skills[child.name] = {
                    "path": str(child),
                    "kind": kind,
                    "points_to": str(child.resolve()) if child.is_symlink() else None,
                }
        project_state["agents"][agent] = {
            "target": str(root),
            "skills": skills,
        }
    return project_state


def discover_projects(scan_dirs: list[str]) -> dict[str, list[str]]:
    """Discover projects with agent skill directories under given paths."""
    found: dict[str, list[str]] = {}
    for scan_dir in scan_dirs:
        base = Path(scan_dir).expanduser().resolve()
        if not base.is_dir():
            continue
        for child in sorted(base.iterdir()):
            if not child.is_dir() or child.name.startswith("."):
                continue
            agents = [a for a in AGENTS if (child / f".{a}" / "skills").is_dir()]
            if agents:
                found[str(child)] = agents
    # Also check @global
    global_agents = [a for a in AGENTS if (Path.home() / f".{a}" / "skills").is_dir()]
    if global_agents:
        found["@global"] = global_agents
    return found


def scan(discover: list[str] | None = None, projects_path: str | Path | None = None) -> dict[str, Any]:
    _, projects_cfg = load_registry(projects_path)
    projects: dict[str, Any] = {}

    # Registered projects
    for project_name, project in projects_cfg.get("projects", {}).items():
        agents = project.get("agents", [])
        projects[project_name] = scan_project(project_name, agents)
        projects[project_name]["managed"] = True

    # Discover unregistered projects
    if discover:
        discovered = discover_projects(discover)
        for project_path, agents in discovered.items():
            if project_path not in projects:
                projects[project_path] = scan_project(project_path, agents)
                projects[project_path]["managed"] = False

    result = {
        "scanned_at": now_iso(),
        "root": str(ROOT),
        "projects": projects,
    }
    ensure_state_dir()
    SCAN_PATH.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    return result


def print_scan(result: dict[str, Any]) -> None:
    skills_cfg, _ = load_registry()

    source_types: dict[str, str] = {}
    for name, s in skills_cfg.get("skills", {}).items():
        source_types[name] = s.get("source", {}).get("type", "owned")

    def skill_tag(name: str, info: dict[str, Any]) -> str:
        st = source_types.get(name, "")
        broken = info["kind"] == "symlink" and not Path(info.get("points_to") or "").exists()
        if broken:
            return red(f"⚠ {name} (broken)")
        if not st:
            return yellow(f"⊘ {name} (unmanaged)")
        if st == "public":
            return cyan(f"☁ {name}")
        if st == "local_path":
            return f"📁 {name}"
        if st == "owned":
            return magenta(f"✎ {name}")
        return dim(f"? {name}")

    for project_name, project_state in sorted(result["projects"].items()):
        short = short_path(project_name)
        agents = project_state.get("agents", {})
        total = sum(len(a.get("skills", {})) for a in agents.values())
        managed = project_state.get("managed", True)
        label = bold(short) if managed else yellow(f"{short} (unregistered)")
        print(f"\n{label} {dim(f'({total} skills)')}")
        print(dim("─" * 50))
        for agent, agent_state in sorted(agents.items()):
            skills = agent_state.get("skills", {})
            if not skills:
                print(f"  {bold(agent)}: {dim('(empty)')}")
                continue
            names = sorted(skills.keys())
            if len(names) <= 5:
                tagged = [skill_tag(n, skills[n]) for n in names]
                print(f"  {bold(agent)}: {', '.join(tagged)}")
            else:
                print(f"  {bold(agent)} {dim(f'({len(names)})')}:")
                for name in names:
                    print(f"    {skill_tag(name, skills[name])}")
    print(f"\n{cyan('☁ public')}  📁 local  {magenta('✎ owned')}  {yellow('⊘ unmanaged')}  {red('⚠ broken')}")
    print(dim(f"Scan saved to {SCAN_PATH}"))


def unique(items: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for item in items:
        if item not in seen:
            result.append(item)
            seen.add(item)
    return result


def expand_bundle(skills_cfg: dict[str, Any], bundle_name: str, stack: tuple[str, ...] = ()) -> list[str]:
    if bundle_name in stack:
        fail(f"bundle cycle detected: {' -> '.join((*stack, bundle_name))}")
    bundle = skills_cfg.get("bundles", {}).get(bundle_name)
    if bundle is None:
        fail(f"unknown bundle: {bundle_name}")
    expanded: list[str] = []
    for parent in bundle.get("extends", []):
        expanded.extend(expand_bundle(skills_cfg, parent, (*stack, bundle_name)))
    expanded.extend(bundle.get("skills", []))
    return unique(expanded)


def desired_skills_for_config(skills_cfg: dict[str, Any], cfg: dict[str, Any]) -> list[str]:
    desired: list[str] = []
    for bundle in cfg.get("bundles", []):
        desired.extend(expand_bundle(skills_cfg, bundle))
    desired.extend(cfg.get("include", []))
    excluded = set(cfg.get("exclude", []))
    return unique([skill for skill in desired if skill not in excluded])


def desired_skills_for_agent(skills_cfg: dict[str, Any], project: dict[str, Any], agent: str) -> list[str]:
    override = project.get("agent_overrides", {}).get(agent)
    # AGY reads a different global directory, but should receive the same
    # managed skill set that is propagated to the shared .agents target.
    if override is None and agent == "agy":
        override = project.get("agent_overrides", {}).get("agents")
    if override is not None:
        return desired_skills_for_config(skills_cfg, override)
    return desired_skills_for_config(skills_cfg, project)


def skill_dest(skill_name: str, skill: dict[str, Any]) -> Path:
    """Return the local path a skill should be linked from.

    - owned / local_path: materialized_path (under materialized/)
    - public: .agents/skills/<name> (git-ignored, managed by npx)
    """
    source_type = skill.get("source", {}).get("type", "owned")
    if source_type == "public":
        return CACHE_DIR / "skills" / skill_name
    raw = skill.get("materialized_path")
    if not raw:
        raw = f"materialized/skills/{skill_name}"
    return resolve_repo_path(raw)


def matches_public_pin(name: str, spec: str) -> bool:
    """Unpinned sources are refreshed explicitly. Pinned sources need lock evidence."""
    repo, _, ref = spec.partition("#")
    if not ref:
        return True
    lock = ROOT / "skills-lock.json"
    if not lock.is_file():
        return False
    try:
        record = json.loads(lock.read_text(encoding="utf-8"))["skills"].get(name)
    except (ValueError, KeyError, TypeError, AttributeError):
        fail(f"invalid skills lock: {lock}")
    return (isinstance(record, dict) and record.get("source") == repo
            and record.get("ref") == ref and bool(record.get("commit")))


def source_sync_action(skill_name: str, skill: dict[str, Any]) -> Action | None:
    source = skill.get("source", {})
    source_type = source.get("type", "owned")
    dest = skill_dest(skill_name, skill)

    if source_type == "owned":
        if not dest.exists():
            return Action("missing_source", skill=skill_name, path=str(dest), source=source, reason="owned path is missing")
        return None

    if source_type == "local_path":
        if dest != ROOT / "materialized" / "skills" / skill_name:
            return Action("config_error", skill=skill_name, reason="invalid materialized path")
        src = Path(source.get("path", "")).expanduser()
        if not src.exists():
            return Action("missing_source", skill=skill_name, path=str(src), source=source, reason="local source path is missing")
        return Action("sync_source", skill=skill_name, path=str(dest), points_to=str(src.resolve()), source=source)

    if source_type == "public":
        spec = source.get("spec") or source.get("repo")
        if not spec:
            return Action("config_error", skill=skill_name, source=source, reason="public source requires spec or repo")
        if (dest / "SKILL.md").is_file() and matches_public_pin(skill_name, spec):
            return None
        return Action("sync_source", skill=skill_name, path=str(dest), points_to=str(spec), source=source)

    return Action("config_error", skill=skill_name, source=source, reason=f"unsupported source type: {source_type}")


def read_owners():
    if not OWNERS.exists():
        return {}
    records = json.loads(OWNERS.read_text())
    if not isinstance(records, dict):
        fail("invalid link ownership records")
    return records


def identity(path, projects_path):
    if not path.is_symlink():
        return None
    st = path.lstat()
    return [str(resolve_projects_path(projects_path)), os.readlink(path),
            st.st_dev, st.st_ino, st.st_ctime_ns]


def reconcile_link(action, owners, projects_path):
    path = Path(action["path"])
    key = str(path)
    if path.parent.resolve() != path.parent:
        raise RuntimeError("skill directory changed")
    if action["type"] != "remove_path":
        dest = Path(action["points_to"])
        if not (dest / "SKILL.md").is_file() or dest.resolve() == path:
            raise RuntimeError("invalid skill source")
    if action["type"] != "create_link":
        # Revalidate after source downloads, before touching any existing link.
        current = identity(path, projects_path)
        if not current or owners.get(key) != current:
            raise RuntimeError("link ownership changed")
        path.unlink()
        del owners[key]
    if action["type"] != "remove_path":
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(dest, target_is_directory=True)
        current = identity(path, projects_path)
        if not current or current[1] != str(dest):
            raise RuntimeError("link changed during creation")
        owners[key] = current
    with tempfile.NamedTemporaryFile(mode="w", dir=STATE_DIR, delete=False) as tmp:
        json.dump(owners, tmp, indent=2)
    os.replace(tmp.name, OWNERS)


def plan(projects_path: str | Path | None = None) -> dict[str, Any]:
    skills_cfg, projects_cfg = load_registry(projects_path)
    actual = scan(projects_path=projects_path)
    actions: list[Action] = []
    desired_tree: dict[str, Any] = {}
    all_desired_skills: set[str] = set()

    for project_name, project in projects_cfg.get("projects", {}).items():
        agents = project.get("agents", [])
        per_agent: dict[str, list[str]] = {}
        for agent in agents:
            skills = desired_skills_for_agent(skills_cfg, project, agent)
            per_agent[agent] = skills
            for skill_name in skills:
                if skill_name not in skills_cfg.get("skills", {}):
                    actions.append(Action("config_error", skill=skill_name, project=project_name, reason="skill is referenced but not declared"))
                    continue
                all_desired_skills.add(skill_name)
        desired_tree[project_name] = {
            "agents": agents,
            "per_agent": per_agent,
        }

    for skill_name in sorted(all_desired_skills):
        action = source_sync_action(skill_name, skills_cfg["skills"][skill_name])
        if action is not None:
            actions.append(action)

    # agents and agy share project paths. Keep every requested skill there.
    targets = {}
    for project, entry in desired_tree.items():
        for agent, names in entry["per_agent"].items():
            root = target_path(project, agent).resolve()
            wanted, observed, _, _ = targets.setdefault(root, (set(), set(), project, agent))
            wanted.update(names)
            observed.update(actual["projects"][project]["agents"][agent]["skills"])

    owners = read_owners()
    protected = []
    for root, (wanted, observed, project, agent) in targets.items():
        for name in sorted(wanted | observed):
            if not name or name in (".", "..") or Path(name).name != name:
                fail("invalid skill name")
            path = root / name
            key = str(path)
            info = dict(skill=name, project=project, agent=agent, path=key)
            if name in wanted:
                skill = skills_cfg.get("skills", {}).get(name)
                if skill is None:
                    continue
                dest = skill_dest(name, skill)
                info["points_to"] = str(dest)
                if not path.is_symlink() and not path.exists():
                    actions.append(Action("create_link", **info))
                    continue
                if path.is_symlink() and path.resolve() == dest.resolve():
                    continue
            current = identity(path, projects_path)
            if current and owners.get(key) == current:
                actions.append(Action("update_link" if name in wanted else "remove_path", **info))
            else:
                reason = "unverified symlink" if current else "existing directory or file"
                protected.append(dict(**info, reason=reason, requested=name in wanted))

    result = {
        "planned_at": now_iso(),
        "root": str(ROOT),
        "desired": desired_tree,
        "protected": protected,
        "summary": summarize(actions),
        "actions": [action.as_dict() for action in actions],
    }
    ensure_state_dir()
    PLAN_PATH.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    return result


def summarize(actions: list[Action]) -> dict[str, int]:
    summary: dict[str, int] = {}
    for action in actions:
        summary[action.type] = summary.get(action.type, 0) + 1
    return summary


def copy_tree(src: Path, dest: Path) -> None:
    if dest.resolve().parent != ROOT / "materialized" / "skills" or dest.is_symlink():
        raise RuntimeError("local copy outside materialized/skills")
    if src.resolve() == dest.resolve():
        return  # same path, nothing to do
    if dest.exists() or dest.is_symlink():
        remove_path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        src,
        dest,
        symlinks=True,
        ignore=shutil.ignore_patterns(".git", "__pycache__", ".DS_Store"),
    )


def sync_public_batch(spec: str, skill_names: list[str]) -> None:
    """Download multiple skills from one repo via a single npx skills add."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    command = ["npx", "skills", "add", spec, "--agent", "universal", "--full-depth", "-y"]
    for name in skill_names:
        command.extend(["--skill", name])
    subprocess.run(command, cwd=ROOT, check=True)
    for name in skill_names:
        dest = CACHE_DIR / "skills" / name
        if not (dest / "SKILL.md").is_file() or not matches_public_pin(name, spec):
            raise RuntimeError(f"public skill did not resolve to {spec}: {name}")


def remove_path(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def apply_invocation_policy(skill_name: str, skill: dict[str, Any]) -> None:
    """Apply an optional registry invocation override to a materialized skill."""
    if "model_invocable" not in skill:
        return
    root = skill_dest(skill_name, skill)
    skill_md = root / "SKILL.md"
    if not skill_md.exists():
        return
    model_invocable = bool(skill["model_invocable"])
    text = skill_md.read_text(encoding="utf-8")
    marker = "disable-model-invocation: true"
    if not model_invocable and marker not in text:
        parts = text.split("---", 2)
        if len(parts) == 3 and parts[0].strip() == "":
            text = parts[0] + "---\n" + parts[1].rstrip() + "\n" + marker + "\n---" + parts[2]
            skill_md.write_text(text, encoding="utf-8")
    elif model_invocable and marker in text:
        skill_md.write_text(text.replace(marker + "\n", ""), encoding="utf-8")

    openai_yaml = root / "agents" / "openai.yaml"
    policy_marker = "allow_implicit_invocation: false"
    yaml_text = openai_yaml.read_text(encoding="utf-8") if openai_yaml.exists() else ""
    if not model_invocable and policy_marker not in yaml_text:
        openai_yaml.parent.mkdir(parents=True, exist_ok=True)
        separator = "\n" if yaml_text and not yaml_text.endswith("\n") else ""
        openai_yaml.write_text(
            yaml_text + separator + "policy:\n  allow_implicit_invocation: false\n",
            encoding="utf-8",
        )
    elif model_invocable and policy_marker in yaml_text:
        lines = [line for line in yaml_text.splitlines() if line.strip() != policy_marker]
        openai_yaml.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


DESTRUCTIVE_ACTIONS = {"remove_path", "update_link"}


def apply_plan(force: bool = False, projects_path: str | Path | None = None) -> dict[str, Any]:
    ensure_state_dir()
    with (STATE_DIR / "apply.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return apply_locked(force, projects_path)


def apply_locked(force, projects_path):
    planned = plan(projects_path=projects_path)
    skills_cfg, _ = load_registry(projects_path)
    owners = read_owners()
    applied: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    warned: list[dict[str, Any]] = []

    if any(a["type"] == "config_error" for a in planned["actions"]):
        fail("resolve registry errors before applying")

    # Batch public syncs by repo
    public_batches: dict[str, list[dict[str, Any]]] = {}
    remaining_actions: list[dict[str, Any]] = []
    for action in planned["actions"]:
        if action["type"] == "sync_source" and action.get("source", {}).get("type") == "public":
            spec = action["points_to"]
            public_batches.setdefault(spec, []).append(action)
        else:
            remaining_actions.append(action)

    for spec, batch in public_batches.items():
        try:
            skill_names = [a["skill"] for a in batch]
            sync_public_batch(spec, skill_names)
            applied.extend(batch)
        except Exception as exc:
            for a in batch:
                skipped.append({**a, "error": str(exc)})

    for action in remaining_actions:
        action_type = action["type"]
        path = Path(action["path"]).expanduser() if action.get("path") else None

        try:
            if action_type in {"missing_source", "config_error"}:
                skipped.append(action)
                continue

            # Destructive actions require --force
            if action_type in DESTRUCTIVE_ACTIONS and not force:
                warned.append(action)
                continue

            if action_type == "sync_source":
                assert path is not None
                source = action.get("source", {})
                if source.get("type") == "local_path":
                    copy_tree(Path(action["points_to"]).expanduser().resolve(), path)
                else:
                    skipped.append({**action, "reason": "unsupported sync source"})
                    continue
                applied.append(action)
                continue

            if action_type in {"create_link", "update_link", "remove_path"}:
                reconcile_link(action, owners, projects_path)
                applied.append(action)
                continue

            skipped.append({**action, "reason": "unknown action"})
        except Exception as exc:  # pragma: no cover - reported to caller
            skipped.append({**action, "error": str(exc)})

    desired_skills = {
        skill_name
        for project in planned["desired"].values()
        for skills in project["per_agent"].values()
        for skill_name in skills
    }
    for skill_name in sorted(desired_skills):
        skill = skills_cfg.get("skills", {}).get(skill_name)
        if skill is None or "model_invocable" not in skill:
            continue
        try:
            apply_invocation_policy(skill_name, skill)
        except Exception as exc:
            skipped.append({"type": "invocation_policy", "skill": skill_name, "error": str(exc)})

    result = {
        "applied_at": now_iso(),
        "protected": planned["protected"],
        "applied": applied,
        "skipped": skipped,
        "warned": warned,
    }
    ensure_state_dir()
    with APPLY_LOG_PATH.open("a") as fh:
        fh.write(json.dumps(result, ensure_ascii=False) + "\n")
    print_apply(result)
    return result


# ── Shared formatting helpers ──

_HOME = str(Path.home())

def short_path(p: str) -> str:
    return p.replace(_HOME + "/Dev/", "").replace(_HOME, "~")

ACTION_ORDER = ("create_link", "update_link", "remove_path")
ACTION_STYLE: dict[str, tuple[str, str, Any]] = {
    "create_link":  ("+", "add",     green),
    "update_link":  ("~", "update",  yellow),
    "remove_path":  ("-", "remove",  red),
}

def _group_actions_by_project(actions: list[dict[str, Any]]) -> dict[str, dict[tuple, list[str]]]:
    """Group link actions by project, then dedup agents with identical signatures."""
    proj_groups: dict[str, dict[str, dict[str, list[str]]]] = {}
    for a in actions:
        if a["type"] not in ACTION_STYLE:
            continue
        proj = short_path(a.get("project", "?"))
        agent = a.get("agent", "?")
        proj_groups.setdefault(proj, {}).setdefault(agent, {}).setdefault(a["type"], []).append(a["skill"])

    result: dict[str, dict[tuple, list[str]]] = {}
    for proj, agents in sorted(proj_groups.items()):
        sigs: dict[tuple, list[str]] = {}
        for agent, types in agents.items():
            sig = tuple(sorted((t, tuple(sorted(s))) for t, s in types.items()))
            sigs.setdefault(sig, []).append(agent)
        result[proj] = sigs
    return result

def _print_syncs(syncs: list[dict[str, Any]], *, header: str = "📦 Synced") -> None:
    if not syncs:
        return
    public = [a for a in syncs if a.get("source", {}).get("type") == "public"]
    local = [a for a in syncs if a.get("source", {}).get("type") != "public"]
    print(f"\n{bold(header)} {dim(f'({len(syncs)})')}")
    print(dim("─" * 60))
    if public:
        by_spec: dict[str, list[str]] = {}
        for a in public:
            by_spec.setdefault(a.get("points_to", "?"), []).append(a["skill"])
        for spec, skills in sorted(by_spec.items()):
            print(f"  {cyan(spec)}: {', '.join(skills)}")
    for a in local:
        src = short_path(a.get("points_to", "")).replace("/Dev/", "~/Dev/") if a.get("points_to") else "?"
        print(f"  {a['skill']:40s} {dim('←')} {src}")

def _print_project_groups(
    grouped: dict[str, dict[tuple, list[str]]],
    *,
    count_label: str = "changes",
    format_skills: Any = None,
) -> None:
    for proj, sigs in grouped.items():
        for sig, agent_list in sigs.items():
            agent_label = ", ".join(sorted(agent_list))
            types = dict(sig)
            total = sum(len(s) for s in types.values())
            print(f"\n{bold(proj)} {dim(f'[{agent_label}]')} {dim(f'({total} {count_label})')}")
            print(dim("─" * 60))
            for action_type in ACTION_ORDER:
                skills = sorted(types.get(action_type, []))
                if not skills:
                    continue
                icon, label, color = ACTION_STYLE[action_type]
                display = format_skills(action_type, skills) if format_skills else ", ".join(skills)
                print(f"  {color(icon)} {color(label)}: {display}")


def print_protected(entries):
    if entries:
        print(f"Protected: {len(entries)} paths left untouched")
        for entry in entries:
            if entry["requested"]:
                print(f"  blocked: {short_path(entry['path'])} ({entry['reason']})")


def print_apply(result: dict[str, Any]) -> None:
    print_protected(result["protected"])
    applied = result["applied"]
    skipped = result["skipped"]
    warned = result.get("warned", [])

    if not applied and not skipped and not warned:
        print(green("✅ Nothing to do."))
        return

    _print_syncs([a for a in applied if a["type"] == "sync_source"])
    grouped = _group_actions_by_project(applied)
    _print_project_groups(grouped, count_label="applied")

    if skipped:
        print(f"\n{yellow(f'⚠️  Skipped ({len(skipped)})')}")
        print(dim("─" * 60))
        for s in skipped:
            print(f"  {yellow(s.get('skill','?'))}: {s.get('reason','') or s.get('error','')}")

    if warned:
        warn_types: dict[str, list[str]] = {}
        for w in warned:
            proj = short_path(w.get("project", "?"))
            warn_types.setdefault(w.get("type", "?"), []).append(f"{w.get('skill','?')} ({proj}/{w.get('agent','?')})")
        print(f"\n{yellow(bold(f'⚠️  {len(warned)} destructive actions held back (use --force to execute):'))}")
        print(dim("─" * 60))
        for wtype, items in warn_types.items():
            print(f"  {yellow(wtype)}: {', '.join(items)}")

    type_counts: dict[str, int] = {}
    for a in applied:
        type_counts[a["type"]] = type_counts.get(a["type"], 0) + 1
    parts = [f"{v} {k}" for k, v in sorted(type_counts.items())]
    detail = ", ".join(parts)
    print(f"\n{bold(f'Applied: {len(applied)}')} {dim(f'({detail})')}")
    if skipped:
        print(yellow(f"Skipped: {len(skipped)}"))
    if warned:
        print(yellow(f"Held back: {len(warned)} (--force to apply)"))


def print_plan(result: dict[str, Any]) -> None:
    print_protected(result["protected"])
    actions = result["actions"]
    summary = result["summary"]
    if not actions:
        print("No executable changes.")
        return

    skills_cfg, _ = load_registry()
    bundle_skills: dict[str, set[str]] = {}
    for bname in skills_cfg.get("bundles", {}):
        bundle_skills[bname] = set(expand_bundle(skills_cfg, bname))

    def format_skills(action_type: str, skill_list: list[str]) -> str:
        if action_type != "create_link":
            return ", ".join(skill_list)
        remaining = set(skill_list)
        parts: list[str] = []
        for bname, bskills in sorted(bundle_skills.items(), key=lambda x: -len(x[1])):
            if bskills and bskills <= remaining:
                parts.append(blue(f"[{bname}]({len(bskills)})"))
                remaining -= bskills
        parts.extend(sorted(remaining))
        return ", ".join(parts)

    _print_syncs([a for a in actions if a["type"] == "sync_source"], header="📦 Sync source")
    grouped = _group_actions_by_project(actions)
    _print_project_groups(grouped, format_skills=format_skills)

    errors = [a for a in actions if a["type"] in ("missing_source", "config_error")]
    if errors:
        print(f"\n{red(f'⚠️  Errors ({len(errors)})')}")
        print(dim("─" * 60))
        for a in errors:
            print(f"  {red(a.get('skill','?'))}: {a.get('reason','')}")

    total = sum(summary.values())
    parts = [f"{v} {k}" for k, v in summary.items()]
    detail = ", ".join(parts)
    print(f"\n{bold(f'Total: {total} actions')} {dim(f'({detail})')}")
    print(dim(f"Plan saved to {PLAN_PATH}"))


def main() -> None:
    parser = argparse.ArgumentParser(description="SelfOps agent runtime")
    sub = parser.add_subparsers(dest="command", required=True)
    scan_cmd = sub.add_parser("scan")
    scan_cmd.add_argument("--discover", nargs="*", metavar="DIR",
                          help="Also scan directories for unregistered projects (default: ~/Dev)")
    scan_cmd.add_argument("--projects", metavar="PATH",
                          help="Use a specific projects.toml instead of registry/projects.toml")
    plan_cmd = sub.add_parser("plan")
    plan_cmd.add_argument("--projects", metavar="PATH",
                          help="Use a specific projects.toml instead of registry/projects.toml")
    apply_cmd = sub.add_parser("apply")
    apply_cmd.add_argument("--force", action="store_true",
                           help="Allow updating or removing verified SelfOps symlinks")
    apply_cmd.add_argument("--projects", metavar="PATH",
                           help="Use a specific projects.toml instead of registry/projects.toml")
    args = parser.parse_args()

    if args.command == "scan":
        discover = args.discover
        if discover is not None and len(discover) == 0:
            _, projects_cfg = load_registry(args.projects)
            discover = projects_cfg.get("scan_dirs", ["~/Dev"])
        print_scan(scan(discover=discover, projects_path=args.projects))
    elif args.command == "plan":
        print_plan(plan(projects_path=args.projects))
    elif args.command == "apply":
        apply_plan(force=args.force, projects_path=args.projects)


if __name__ == "__main__":
    main()

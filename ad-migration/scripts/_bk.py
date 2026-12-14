"""Shared helpers for ad-migration scripts. Not a workflow entry point."""
import re
import subprocess
from pathlib import Path

MAP_PATH = Path(r"C:\Users\Alpha\.agents\gitea-workspace-map.yaml")
MIGRATION_ROOT = Path(r"E:\aaa_Ada\project\migration")
MATRIX_PATH = MIGRATION_ROOT / "library-core-matrix.xlsx"
MATRIX_SHEET = "核心库"
LONG_SHEET = "核心库_长表"
LEGEND_SHEET = "图例与来源"


def unquote(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def load_projects(map_path=MAP_PATH):
    """Return (tag, workspace, branch) from gitea-workspace-map.yaml."""
    text = Path(map_path).read_text(encoding="utf-8")
    current = None
    items = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("-"):
            if current:
                items.append(current)
            current = {}
            rest = stripped[1:].strip()
            if rest and ":" in rest:
                key, value = rest.split(":", 1)
                current[key.strip()] = unquote(value)
            continue
        if current is not None and ":" in stripped:
            key, value = stripped.split(":", 1)
            current[key.strip()] = unquote(value)
    if current:
        items.append(current)
    projects = []
    for item in items:
        tag = item.get("tag") or ""
        workspace = item.get("workspace") or ""
        branch = item.get("branch") or ""
        if not tag or not workspace or not branch:
            continue
        projects.append((tag, str(Path(workspace)), branch))
    return projects


def git(cwd, *args, check=True):
    result = subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} in {cwd} failed:\n{result.stderr}")
    return result


def resolve_ref(cwd, branch):
    for ref in (branch, f"origin/{branch}"):
        result = git(cwd, "rev-parse", "--verify", "--quiet", ref, check=False)
        if result.returncode == 0 and result.stdout.strip():
            return ref, result.stdout.strip()
    return None, None


def name_key(value):
    return re.sub(r"[-_\s]", "", value).casefold()


def matches_name(dirname, names):
    raw = dirname.casefold()
    folded = name_key(dirname)
    for name in names:
        if raw == name.casefold() or folded == name_key(name):
            return True
    return False


def find_module(cwd, ref, names):
    """Top-level directory first, then a nested directory with the same name."""
    listed = git(cwd, "ls-tree", "-d", "--name-only", ref)
    tops = [line.strip() for line in listed.stdout.splitlines() if line.strip()]
    hits = [item for item in tops if matches_name(item, names)]
    if hits:
        return hits[0]
    nested = git(cwd, "ls-tree", "-r", "-d", "--name-only", ref)
    for line in nested.stdout.splitlines():
        path = line.strip().replace("\\", "/")
        if not path or "/build/" in f"/{path.lower()}" or path.lower().startswith("build/"):
            continue
        if matches_name(path.split("/")[-1], names):
            return path
    return None


def list_sources(cwd, ref, module):
    listed = git(cwd, "ls-tree", "-r", "--name-only", f"{ref}:{module}")
    files = []
    for line in listed.stdout.splitlines():
        path = line.strip().replace("\\", "/")
        if not path:
            continue
        low = path.lower()
        if "/build/" in f"/{low}" or low.startswith("build/"):
            continue
        if low.startswith("src/main/java/") and low.endswith((".java", ".kt")):
            files.append(path)
    return files


def blob(cwd, ref, module, rel):
    result = git(cwd, "rev-parse", f"{ref}:{module}/{rel}", check=False)
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def library_names(library, aliases):
    names = [library]
    names.extend(aliases or [])
    return names


def with_core(projects, core, core_branch):
    if not core:
        return list(projects)
    return [("core", str(Path(core)), core_branch or "main")] + list(projects)

"""List one library's sources on mapped branches without checking them out.

Reads gitea-workspace-map.yaml. Pass --core for the core repo.
Match directory names case-insensitively, ignoring '-' and '_'.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bk import MIGRATION_ROOT, blob, find_module, git, library_names, list_sources, load_projects, resolve_ref, with_core


def main():
    parser = argparse.ArgumentParser(description="Inventory a library across mapped product checkouts.")
    parser.add_argument("library")
    parser.add_argument("--alias", action="append", default=[], help="Extra directory name. Repeatable.")
    parser.add_argument("--map")
    parser.add_argument("--core", help="Core repo checkout. Omitted unless passed.")
    parser.add_argument("--core-branch", default="main")
    parser.add_argument("--out", help="Default: migration/<library>/<library>-inventory.txt")
    args = parser.parse_args()

    names = library_names(args.library, args.alias)
    projects = with_core(load_projects(args.map) if args.map else load_projects(), args.core, args.core_branch)
    lines = []
    inventories = {}
    for tag, cwd, branch in projects:
        ref, sha = resolve_ref(cwd, branch)
        head = git(cwd, "rev-parse", "--abbrev-ref", "HEAD", check=False).stdout.strip()
        lines.append(f"## {tag}")
        lines.append(f"cwd={cwd}")
        lines.append(f"wanted={branch} resolved={ref} sha={sha} HEAD={head}")
        if not ref:
            lines.append("MISSING REF")
            lines.append("")
            continue
        module = find_module(cwd, ref, names)
        lines.append(f"module={module}")
        if not module:
            lines.append("")
            continue
        files = list_sources(cwd, ref, module)
        hashes = {path: blob(cwd, ref, module, path) for path in files}
        inventories[tag] = hashes
        lines.append(f"src_main={len(files)}")
        lines.append("")

    tags = list(inventories)
    all_paths = set()
    for files in inventories.values():
        all_paths.update(files)
    lines.append("# path presence")
    lines.append("path\t" + "\t".join(tags))
    partial = 0
    for path in sorted(all_paths):
        flags = ["Y" if path in inventories[tag] else "-" for tag in tags]
        if flags.count("Y") != len(tags):
            partial += 1
            lines.append(path + "\t" + "\t".join(flags))
    lines.append(f"partial={partial} total={len(all_paths)}")

    lines.append("# content diffs on shared paths")
    differing = 0
    for path in sorted(all_paths):
        groups = {}
        for tag in tags:
            digest = inventories[tag].get(path)
            if digest is None:
                continue
            groups.setdefault(digest, []).append(tag)
        if len(groups) > 1:
            differing += 1
            parts = [" | ".join(owners) + f" ({digest[:8]})" for digest, owners in groups.items()]
            lines.append(path + " :: " + " || ".join(parts))
    lines.append(f"differing_shared_paths={differing}")

    out = Path(args.out) if args.out else MIGRATION_ROOT / args.library / f"{args.library}-inventory.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(out)
    print("projects", tags)
    print("partial", partial, "diffs", differing)


if __name__ == "__main__":
    main()

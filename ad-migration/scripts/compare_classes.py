"""Compare library classes by file name, across mapped checkouts.

Package prefixes are not hardcoded. The same file name in different
directories is reported as a package-path difference.
"""
import argparse
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bk import MIGRATION_ROOT, blob, find_module, library_names, list_sources, load_projects, resolve_ref, with_core


def index_files(files):
    """Map file name to repo-relative paths. Duplicate names stay visible."""
    grouped = defaultdict(list)
    for path in files:
        grouped[path.split("/")[-1]].append(path)
    return grouped


def main():
    parser = argparse.ArgumentParser(description="Compare class file names for one library.")
    parser.add_argument("library")
    parser.add_argument("--alias", action="append", default=[])
    parser.add_argument("--map")
    parser.add_argument("--core")
    parser.add_argument("--core-branch", default="main")
    parser.add_argument("--out")
    args = parser.parse_args()

    names = library_names(args.library, args.alias)
    projects = with_core(load_projects(args.map) if args.map else load_projects(), args.core, args.core_branch)
    inv = {}
    lines = []
    for tag, cwd, branch in projects:
        ref, _sha = resolve_ref(cwd, branch)
        if not ref:
            lines.append(f"## {tag} MISSING REF {branch}")
            continue
        module = find_module(cwd, ref, names)
        if not module:
            lines.append(f"## {tag} no module")
            continue
        files = list_sources(cwd, ref, module)
        inv[tag] = {"cwd": cwd, "ref": ref, "module": module, "by_name": index_files(files)}

    tags = list(inv)
    all_names = set()
    for item in inv.values():
        all_names.update(item["by_name"])
    lines.append("counts: " + ", ".join(f"{tag}={len(inv[tag]['by_name'])}" for tag in tags))
    lines.append(f"union={len(all_names)}")

    lines.append("\n# missing")
    for tag in tags:
        missing = sorted(all_names - set(inv[tag]["by_name"]))
        lines.append(f"## {tag} missing {len(missing)}")
        for class_name in missing:
            owners = [owner for owner in tags if class_name in inv[owner]["by_name"]]
            lines.append(f"  {class_name}  <- {', '.join(owners)}")

    lines.append("\n# same file name, different path")
    for class_name in sorted(all_names):
        paths = {}
        for tag in tags:
            rels = inv[tag]["by_name"].get(class_name)
            if not rels:
                continue
            paths[tag] = tuple(rels)
        unique = {tuple(rels) for rels in paths.values()}
        if len(unique) > 1:
            shown = "; ".join(f"{tag}:{','.join(rels)}" for tag, rels in paths.items())
            lines.append(f"{class_name} :: {shown}")

    lines.append("\n# content groups")
    differing = 0
    for class_name in sorted(all_names):
        groups = defaultdict(list)
        for tag in tags:
            rels = inv[tag]["by_name"].get(class_name)
            if not rels:
                continue
            for rel in rels:
                digest = blob(inv[tag]["cwd"], inv[tag]["ref"], inv[tag]["module"], rel)
                groups[digest].append(f"{tag}:{rel}")
        if len(groups) > 1:
            differing += 1
            parts = [f"{'+'.join(owners)}@{(digest or '')[:7]}" for digest, owners in groups.items()]
            lines.append(f"{class_name} :: {' || '.join(parts)}")
    lines.append(f"differing={differing}")

    lines.append("\n# identical file-name sets and blobs")
    for index, left in enumerate(tags):
        for right in tags[index + 1 :]:
            left_names = set(inv[left]["by_name"])
            right_names = set(inv[right]["by_name"])
            if left_names != right_names:
                continue
            same = True
            for class_name in left_names:
                left_rels = inv[left]["by_name"][class_name]
                right_rels = inv[right]["by_name"][class_name]
                if len(left_rels) != 1 or len(right_rels) != 1:
                    same = False
                    break
                left_blob = blob(inv[left]["cwd"], inv[left]["ref"], inv[left]["module"], left_rels[0])
                right_blob = blob(inv[right]["cwd"], inv[right]["ref"], inv[right]["module"], right_rels[0])
                if left_blob != right_blob:
                    same = False
                    break
            if same:
                lines.append(f"IDENTICAL {left} == {right}")

    out = Path(args.out) if args.out else MIGRATION_ROOT / args.library / f"{args.library}-classes.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()

"""Diff two source trees by class file name.

package and import lines are ignored. Other lines are compared as stripped text.
"""
import argparse
import difflib
import sys
from collections import defaultdict
from pathlib import Path


def collect(root):
    grouped = defaultdict(list)
    base = Path(root)
    if not base.is_dir():
        raise SystemExit(f"not a directory: {root}")
    for path in base.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in {".java", ".kt"}:
            continue
        if "build" in {part.lower() for part in path.parts}:
            continue
        grouped[path.name].append(path)
    return grouped


def pair_key(path, root):
    return path.relative_to(root).as_posix()


def choose_pair(left_paths, right_paths, left_root, right_root):
    if len(left_paths) == 1 and len(right_paths) == 1:
        return left_paths[0], right_paths[0]
    right_by_suffix = {pair_key(path, right_root): path for path in right_paths}
    for left in left_paths:
        left_rel = pair_key(left, left_root)
        for right_rel, right in right_by_suffix.items():
            if left_rel == right_rel or left_rel.endswith("/" + right_rel) or right_rel.endswith("/" + left_rel):
                return left, right
    return left_paths[0], right_paths[0]


def normalize(path):
    lines = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        stripped = line.strip()
        if stripped.startswith("package ") or stripped.startswith("import "):
            continue
        lines.append(stripped)
    return lines


def main():
    parser = argparse.ArgumentParser(description="Diff two trees by class file name, ignoring package and import lines.")
    parser.add_argument("--left", required=True)
    parser.add_argument("--right", required=True)
    parser.add_argument("--out")
    parser.add_argument("--limit", type=int, default=120, help="Changed lines kept per class.")
    args = parser.parse_args()

    left_root = Path(args.left)
    right_root = Path(args.right)
    left = collect(left_root)
    right = collect(right_root)
    names = sorted(set(left) | set(right))
    out = []
    for name in names:
        left_paths = left.get(name, [])
        right_paths = right.get(name, [])
        if not left_paths or not right_paths:
            side = "left-only" if left_paths else "right-only"
            out.append(f"## {name} {side}")
            out.append("")
            continue
        left_path, right_path = choose_pair(left_paths, right_paths, left_root, right_root)
        diff = list(
            difflib.unified_diff(
                normalize(left_path),
                normalize(right_path),
                fromfile=str(left_path),
                tofile=str(right_path),
                lineterm="",
            )
        )
        changed = [line for line in diff if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))]
        out.append(f"## {name} changed_lines={len(changed)}")
        out.extend(changed[: args.limit])
        if len(changed) > args.limit:
            out.append(f"... {len(changed) - args.limit} more")
        out.append("")

    text = "\n".join(out)
    if args.out:
        destination = Path(args.out)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(text, encoding="utf-8")
        print(destination)
    else:
        print(text)
    print(f"classes={len(names)}", file=sys.stderr)


if __name__ == "__main__":
    main()

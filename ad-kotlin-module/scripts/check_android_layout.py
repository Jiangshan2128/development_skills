#!/usr/bin/env python3
"""检查 feature android 模块中的 Kotlin 文件是否符合 ad-kotlin-module 目录层级约定。

约定（相对 android 包根，例如 .../feature/foo/android/）：
  - *Feature.kt                         模块根（XXXFeature）
  - ui/*.kt                             Activity 等非 Compose 文件
  - ui/compose/**/*.kt                  全部 Compose 组件
  - viewmodel/androidmodel/**/*.kt      UI / Android 相关 model
  - viewmodel/viewmodel/**/*.kt         ViewModel
  - utils/**/*.kt 或 Utils/**/*.kt      工具类

用法：
  # 检查 git 新增 / 未跟踪的 Kotlin 源文件（默认）
  python check_android_layout.py --git

  # 检查某个 android 模块下全部 Kotlin 源文件
  python check_android_layout.py --module feature-about-help/android

  # 检查显式文件列表
  python check_android_layout.py path/to/A.kt path/to/B.kt
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

REPO_MARKERS = ("settings.gradle", "settings.gradle.kts")
ANDROID_SRC_RE = re.compile(
    r"[/\\]feature-[^/\\]+[/\\]android[/\\]src[/\\](?:main|test|androidTest)[/\\]java[/\\]",
    re.IGNORECASE,
)
# .../java/<packages>/android/<relative>
PACKAGE_ANDROID_ROOT_RE = re.compile(
    r"(.+[/\\]src[/\\](?:main|test|androidTest)[/\\]java[/\\].+?[/\\]android)[/\\](.+)$",
    re.IGNORECASE,
)

ALLOWED_ROOT = re.compile(r"^[^/\\]+Feature\.kt$", re.IGNORECASE)
ALLOWED_UI = re.compile(r"^ui[/\\][^/\\]+\.kt$", re.IGNORECASE)
ALLOWED_UI_COMPOSE = re.compile(r"^ui[/\\]compose[/\\].+\.kt$", re.IGNORECASE)
ALLOWED_ANDROID_MODEL = re.compile(r"^viewmodel[/\\]androidmodel[/\\].+\.kt$", re.IGNORECASE)
ALLOWED_VIEWMODEL = re.compile(r"^viewmodel[/\\]viewmodel[/\\].+\.kt$", re.IGNORECASE)
ALLOWED_UTILS = re.compile(r"^[Uu]tils[/\\].+\.kt$", re.IGNORECASE)


def find_repo_root(start: Path) -> Path:
    cur = start.resolve()
    for p in [cur, *cur.parents]:
        if any((p / m).exists() for m in REPO_MARKERS):
            return p
    raise SystemExit(f"找不到仓库根（缺少 {' / '.join(REPO_MARKERS)}）: {start}")


def normalize(path: str) -> str:
    return path.replace("\\", "/")


def is_feature_android_kt(path: Path) -> bool:
    s = normalize(str(path))
    return bool(ANDROID_SRC_RE.search(s)) and s.lower().endswith(".kt")


def split_android_relative(path: Path) -> tuple[str, str] | None:
    """返回 (android 包根绝对路径, 相对包根的路径)，非约定树则 None。"""
    m = PACKAGE_ANDROID_ROOT_RE.search(normalize(str(path.resolve())))
    if not m:
        return None
    return m.group(1), m.group(2)


def classify(relative: str) -> str | None:
    """命中约定返回规则名，否则 None。"""
    rel = normalize(relative)
    if ALLOWED_ROOT.match(rel):
        return "root Feature"
    if ALLOWED_UI_COMPOSE.match(rel):
        return "ui/compose"
    if ALLOWED_UI.match(rel):
        return "ui (Activity 等)"
    if ALLOWED_ANDROID_MODEL.match(rel):
        return "viewmodel/androidmodel"
    if ALLOWED_VIEWMODEL.match(rel):
        return "viewmodel/viewmodel"
    if ALLOWED_UTILS.match(rel):
        return "utils"
    return None


def hint(relative: str) -> str:
    rel = normalize(relative)
    if re.match(r"^viewmodel[/\\][^/\\]+\.kt$", rel, re.I):
        return "ViewModel 应放在 viewmodel/viewmodel/；model 放在 viewmodel/androidmodel/"
    if re.match(r"^theme[/\\]", rel, re.I):
        return "Compose theme 应放在 ui/compose/"
    if re.match(r"^ui[/\\].+/", rel, re.I) and not rel.lower().startswith("ui/compose/"):
        return "ui 下除 Activity 外的组件应放在 ui/compose/"
    if "/" not in rel and "\\" not in rel:
        return "模块根仅允许 *Feature.kt；工具类放 utils/，其余按层级放入子目录"
    return (
        "允许: *Feature.kt | ui/*.kt | ui/compose/** | "
        "viewmodel/androidmodel/** | viewmodel/viewmodel/** | utils/**"
    )


def git_new_kt_files(repo: Path) -> list[Path]:
    """未跟踪 + 暂存/工作区中的新增文件。"""
    files: set[Path] = set()

    def run(*args: str) -> list[str]:
        r = subprocess.run(
            ["git", *args],
            cwd=repo,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if r.returncode != 0:
            return []
        return [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]

    for line in run("ls-files", "--others", "--exclude-standard"):
        files.add(repo / line)
    for line in run("diff", "--name-only", "--diff-filter=A", "HEAD"):
        files.add(repo / line)
    for line in run("diff", "--cached", "--name-only", "--diff-filter=A"):
        files.add(repo / line)
    # 重命名/复制导致的新路径：status 中 ?? 与 A
    for line in run("status", "--porcelain", "-u"):
        # XY PATH or XY ORIG -> PATH
        if len(line) < 4:
            continue
        code, rest = line[:2], line[3:].strip()
        if "->" in rest:
            rest = rest.split("->", 1)[1].strip()
        if code[0] in {"?", "A"} or code[1] in {"?", "A"}:
            files.add(repo / rest)

    return sorted(p for p in files if p.is_file() and is_feature_android_kt(p))


def module_kt_files(module: Path) -> list[Path]:
    src_roots = [
        module / "src" / "main" / "java",
        module / "src" / "test" / "java",
        module / "src" / "androidTest" / "java",
    ]
    out: list[Path] = []
    for root in src_roots:
        if root.is_dir():
            out.extend(sorted(root.rglob("*.kt")))
    return out


def check_files(paths: list[Path]) -> list[tuple[Path, str, str]]:
    """返回 [(path, relative_or_note, hint)] 违规列表。"""
    violations: list[tuple[Path, str, str]] = []
    for path in paths:
        if not is_feature_android_kt(path):
            continue
        split = split_android_relative(path)
        if split is None:
            violations.append(
                (
                    path,
                    "(无法解析 android 包根)",
                    "Kotlin 源应在 feature-*/android/src/*/java/**/android/ 下",
                )
            )
            continue
        _, relative = split
        if classify(relative) is None:
            violations.append((path, relative, hint(relative)))
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description="检查 feature android 模块目录层级约定")
    parser.add_argument(
        "--git",
        action="store_true",
        help="只检查 git 新增/未跟踪的 feature android Kotlin 文件（默认模式）",
    )
    parser.add_argument(
        "--module",
        type=Path,
        help="检查指定 feature-*/android 模块下全部 Kotlin 源文件",
    )
    parser.add_argument(
        "files",
        nargs="*",
        type=Path,
        help="显式文件路径",
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=None,
        help="仓库根；默认从 cwd 向上查找",
    )
    args = parser.parse_args()

    repo = find_repo_root(args.repo or Path.cwd())

    if args.module:
        module = args.module if args.module.is_absolute() else repo / args.module
        if not module.is_dir():
            print(f"模块目录不存在: {module}", file=sys.stderr)
            return 2
        targets = module_kt_files(module)
        mode = f"module={module.relative_to(repo) if module.is_relative_to(repo) else module}"
    elif args.files:
        targets = [p if p.is_absolute() else repo / p for p in args.files]
        mode = "explicit files"
    else:
        # 无参数时等价 --git
        targets = git_new_kt_files(repo)
        mode = "git new/untracked"

    targets = [p.resolve() for p in targets if p.suffix.lower() == ".kt"]
    print(f"[check_android_layout] repo={repo}")
    print(f"[check_android_layout] mode={mode} files={len(targets)}")

    if not targets:
        print("没有需要检查的 feature android Kotlin 文件。")
        return 0

    ok = 0
    for path in targets:
        if not is_feature_android_kt(path):
            continue
        split = split_android_relative(path)
        if split is None:
            continue
        _, relative = split
        rule = classify(relative)
        if rule:
            ok += 1
            print(f"  OK  {normalize(relative)}  ({rule})")

    violations = check_files(targets)
    if not violations:
        print(f"通过：{ok} 个文件符合目录约定。")
        return 0

    sys.stdout.flush()
    print(f"\n违规：{len(violations)} 个文件不符合目录约定：", file=sys.stderr)
    for path, relative, msg in violations:
        try:
            show = path.relative_to(repo)
        except ValueError:
            show = path
        print(f"  FAIL {normalize(str(show))}", file=sys.stderr)
        print(f"       relative: {normalize(relative)}", file=sys.stderr)
        print(f"       hint: {msg}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""校验码速标定报文 xlsx：打印每行发言单元数。"""

from __future__ import annotations

import argparse
from pathlib import Path

from openpyxl import load_workbook

from voice_char_count import count_spoken_units

DEFAULT_PATH = Path(r"E:\aaa_Ada\res\HJ01\voice\messages\码速标定样本_200_500_800.xlsx")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verify spoken-unit counts in message xlsx")
    parser.add_argument(
        "path",
        nargs="?",
        type=Path,
        default=DEFAULT_PATH,
        help=f"xlsx path (default: {DEFAULT_PATH})",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    wb = load_workbook(args.path)
    ws = wb.active
    print("sheet:", ws.title)
    print("path:", args.path)
    for row in ws.iter_rows(min_row=1, max_row=4, max_col=2, values_only=True):
        name, text = row
        if name == "名称":
            print("header:", name, text)
            continue
        units = count_spoken_units(text or "")
        print(f"{name}: units={units} raw_len={len(text or '')}")
        print("  preview:", (text or "")[:60], "...")


if __name__ == "__main__":
    main()

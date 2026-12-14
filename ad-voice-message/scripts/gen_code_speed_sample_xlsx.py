# -*- coding: utf-8 -*-
"""生成码速标定用 Excel：三报文，发言单元数分别为 200 / 500 / 800（不计标点）。"""

from __future__ import annotations

import argparse
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from voice_char_count import count_spoken_units, expand_to_units

# Source: maritime voice-broadcast style prose for calibration samples.
SEED = [
    "各位船员朋友大家好这里是东方之舟号驾驶台现在北京时间上午九点三十分本船位于东海航行水域",
    "当前海况东北风四到五级轻浪能见度约八海里请各岗位保持瞭望严格执行航行值班制度注意避让渔船与过往商船",
    "左舷发现目标船舶方位约零三零距离约三海里相对运动接近请值班驾驶员继续标绘并准备必要时采取避碰行动",
    "主机转速正常舵机工作正常导航雷达与甚高频通信设备运行正常请机舱与驾驶台保持密切联络",
    "进港靠泊口令左满舵停车前进一完车系好头缆尾缆交叉缆注意缆绳受力情况报告本岗位情况",
    "现在进行消防演习请全体船员按应变部署表就位佩戴好个人防护装备检查灭火器与消防栓可用性",
    "航行途中如遇能见度下降应立即减速鸣放雾号加强瞭望并按规定开启航行灯与雷达值守",
    "收到岸台气象预报本海域将有阵雨并伴有短时大风请加固甲板活动物并提醒乘客注意安全",
    "通信值班请使用标准通话用语重复关键内容确认收妥并记录时间船位与对方识别信息",
    "完成本班巡检后请将情况写入航海日志并向接班人员交接未尽事项与注意事项",
]

TARGETS = [
    ("码速样本 200字", 200),
    ("码速样本 500字", 500),
    ("码速样本 800字", 800),
]

DEFAULT_OUTPUT = Path(r"E:\aaa_Ada\res\HJ01\voice\messages\码速标定样本_200_500_800.xlsx")


def build_rows() -> list[tuple[str, str, int]]:
    rows: list[tuple[str, str, int]] = []
    for name, target in TARGETS:
        text = expand_to_units(SEED, target)
        units = count_spoken_units(text)
        if units != target:
            raise SystemExit(f"字数未命中: {name} expected={target} actual={units}")
        rows.append((name, text, units))
    return rows


def write_excel(rows: list[tuple[str, str, int]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "报文"
    font = Font(name="Arial", size=11)
    wrap = Alignment(wrap_text=True, vertical="top")

    ws["A1"] = "名称"
    ws["B1"] = "报文"
    ws["A1"].font = font
    ws["B1"].font = font

    for idx, (name, text, _) in enumerate(rows, start=2):
        ws.cell(row=idx, column=1, value=name).font = font
        cell = ws.cell(row=idx, column=2, value=text)
        cell.font = font
        cell.alignment = wrap

    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 80
    wb.save(path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate code-speed calibration message xlsx")
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"output xlsx path (default: {DEFAULT_OUTPUT})",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = build_rows()
    write_excel(rows, args.out)
    print("written:", args.out)
    print("verified counts (punctuation excluded):")
    for name, text, units in rows:
        print(f"  {name}: {units}  text_len={len(text)}")


if __name__ == "__main__":
    main()

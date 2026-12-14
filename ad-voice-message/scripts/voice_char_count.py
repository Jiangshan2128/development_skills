# -*- coding: utf-8 -*-
"""字数统计：汉字按字计；连续英文/数字按词计；标点、空白、符号不计入。

与 HJ01 VoiceCodeSpeed.countSpokenUnits 规则对齐，便于码速标定样本制作。
"""

from __future__ import annotations

import unicodedata


def count_spoken_units(text: str) -> int:
    """统计发言单元数（不算标点/空白）。"""
    count = 0
    in_word = False
    for ch in text:
        if _is_han(ch):
            count += 1
            in_word = False
        elif ch.isalnum():
            if not in_word:
                count += 1
            in_word = True
        else:
            in_word = False
    return count


def _is_han(ch: str) -> bool:
    return unicodedata.name(ch, "").startswith("CJK UNIFIED IDEOGRAPH")


def trim_to_units(text: str, target: int) -> str:
    """按目标单元数截断文本；标点会保留到最后一个计入字符之后。"""
    if target <= 0:
        return ""
    out: list[str] = []
    units = 0
    in_word = False
    for ch in text:
        if _is_han(ch):
            if units >= target:
                break
            out.append(ch)
            units += 1
            in_word = False
        elif ch.isalnum():
            if not in_word:
                if units >= target:
                    break
                units += 1
            out.append(ch)
            in_word = True
        else:
            # 标点：仅在已有正文后保留，且不超额后再追加过多尾部标点
            if units == 0:
                continue
            if units >= target:
                # 允许紧跟一个句末标点，提升可读性
                if ch in "。！？；.!?" and (not out or out[-1] not in "。！？；.!?"):
                    out.append(ch)
                break
            out.append(ch)
            in_word = False
    return "".join(out)


def expand_to_units(seed_paragraphs: list[str], target: int) -> str:
    """循环拼接段落，再精确截到 target 单元。"""
    pool = "\n".join(seed_paragraphs)
    buf = []
    while count_spoken_units("".join(buf)) < target:
        buf.append(pool)
        buf.append("\n")
    return trim_to_units("".join(buf), target)


if __name__ == "__main__":
    sample = "各位船员朋友，大家好！Hello world 123。"
    print(count_spoken_units(sample), sample)

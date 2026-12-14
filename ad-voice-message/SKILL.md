---
name: ad-voice-message
description: >-
  Generates and verifies HJ01 voice-broadcast message samples (报文) with exact
  spoken-unit counts for code-speed calibration. Aligns with
  VoiceCodeSpeed.countSpokenUnits and TRAINING_CODE_SPEEDS (200/500/800).
  Use when the user asks to 生成报文, 码速标定样本, voice message xlsx,
  spoken-unit count, or calibrate originalCodeSpeed sample text.
description_zh: >-
  生成/校验听报训练用报文样本（按发言单元数精确到 200/500/800），与
  VoiceCodeSpeed.countSpokenUnits 规则对齐。触发词：生成报文、码速标定、
  听报样本、发言单元、originalCodeSpeed 样本。
---

# BK Voice Message Sample

生成听报（voice-broadcast）码速标定用报文 Excel，字数规则必须与 App 内
`VoiceCodeSpeed.countSpokenUnits` 一致。

## Rule

- 发言单元：每个汉字计 1；连续英文/数字整段计 1；空白、换行、标点与其它符号不计。
- 默认目标档位与 `TRAINING_CODE_SPEEDS` 对齐：`200 / 500 / 800`。
- 生成后必须跑校验；单元数未命中目标则失败，禁止“差不多就行”。
- Excel 列：`A=名称`，`B=报文`；表名默认 `报文`。
- 依赖：`openpyxl`（本机 Python）。脚本在本 skill 的 `scripts/` 下。

## Scripts

路径均相对本 skill 根目录。

| 脚本 | 作用 |
|------|------|
| `scripts/voice_char_count.py` | 发言单元统计 / 截断 / 扩写到目标字数 |
| `scripts/gen_code_speed_sample_xlsx.py` | 生成三档样本 xlsx |
| `scripts/verify_sample_xlsx.py` | 读回 xlsx 并打印每行单元数 |

默认输出：

`E:\aaa_Ada\res\HJ01\voice\messages\码速标定样本_200_500_800.xlsx`

可用 `--out` / 位置参数覆盖。

## Workflow

1. **确认目标**
   - 档位（默认 200/500/800）与输出路径；用户另给种子文案时改 `SEED` 或改为入参。
2. **生成**
   ```bash
   python scripts/gen_code_speed_sample_xlsx.py
   # 或
   python scripts/gen_code_speed_sample_xlsx.py --out "D:\path\to\out.xlsx"
   ```
3. **校验**
   ```bash
   python scripts/verify_sample_xlsx.py
   # 或
   python scripts/verify_sample_xlsx.py "D:\path\to\out.xlsx"
   ```
   期望：三行报文的 `units` 分别为 200、500、800。
4. **单句试算**（改文案 / 手改正文时）
   ```bash
   python scripts/voice_char_count.py
   ```
   或在 Python 中 `from voice_char_count import count_spoken_units`。

## Notes

- 若 Kotlin 侧 `countSpokenUnits` 规则变更，先改 `voice_char_count.py`，再重生成样本。
- 仓库里若仍有临时 `scripts/*.py` 副本，以本 skill 下脚本为准；标定产物放资源目录，不要提交进 App 源码树 unless 用户明确要求。

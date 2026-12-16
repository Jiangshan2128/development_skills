---
name: ad-mp3-to-wav
description: >-
  Converts MP3 (or a folder of MP3s) to 16-bit PCM WAV with peasy-audio 0.2.1
  and the local FFmpeg bin that contains both ffmpeg.exe and ffprobe.exe.
  Use when the user asks to 转 wav, 转换成wav, mp3 转 wav, peasy-audio, or
  prepare a ZipVoice reference clip from an mp3.
description_zh: >-
  用 peasy-audio 0.2.1 把 mp3 转成 16-bit PCM wav。必须使用
  E:\aaa_Ada\project\FFmpeg\bin 里的 ffmpeg.exe 和 ffprobe.exe。
  触发词：转 wav、mp3 转 wav、peasy-audio、ZipVoice 参考音频。
---

# MP3 转 WAV（peasy-audio）

用 `peasy-audio==0.2.1` 把 mp3 转成 ZipVoice `WavPcm` 能读的 16-bit PCM wav。不要改用 PyAV、soundfile 或 imageio-ffmpeg 代替这次转换。

## 本机路径

| 用途 | 路径 |
|------|------|
| 可执行文件 | `E:\aaa_Ada\project\FFmpeg\bin`（`ffmpeg.exe`、`ffprobe.exe` 和同目录 DLL） |
| 源码树 | `E:\aaa_Ada\project\FFmpeg\FFmpeg`（只有源码，不能运行） |

可用环境变量 `AD_FFMPEG_BIN` 或脚本参数 `--ffmpeg-bin` 覆盖可执行文件目录。

## 依赖

```bash
python -m pip install "peasy-audio==0.2.1"
```

包内 `__version__` 可能仍打印 `0.1.0`。以 `importlib.metadata.version("peasy-audio")` 为准，必须是 `0.2.1`。

pydub 解码 mp3 时会调用 **ffprobe** 取 json，再调用 **ffmpeg** 导出 wav。只把 `ffmpeg.exe` 复制成 `ffprobe.exe` 无效，那个二进制仍按 ffmpeg 启动，不会输出 json。

## Workflow

1. 确认输入是单个 `.mp3`，或一个目录（转换其中全部 `*.mp3`）。用户写「mav」时按 wav 处理。
2. 确认 `ffmpeg.exe` 和 `ffprobe.exe` 都在 bin 目录。缺了就停，不要去编译源码树，本机没有 gcc / cl / clang。
3. 运行本 skill 的脚本。在 PowerShell 里不要用带分号的 `python -c`，分号会被外壳改写成错误跳转。

```bash
python scripts/mp3_to_wav.py "E:\path\to\file.mp3"
python scripts/mp3_to_wav.py "E:\path\to\folder"
```

脚本会把 bin 目录加到 `PATH` 前面再调用 `peasy_audio.convert(..., target_format="wav")`，wav 写到源文件同目录、同名 `.wav`。

4. 看脚本打印的 `tag`、声道、采样率、位深、时长。`tag` 必须是 `1`，位深必须是 `16`。这才是 ZipVoice 参考音频可读的格式。mp3、32-bit float wav（format tag 3）会被 `WavPcm.read` 拒绝。

## 不要做的事

- 不要用 FFmpeg 源码目录当作转换器。
- 不要用 imageio-ffmpeg 自带的 ffmpeg 冒充 ffprobe。
- 不要只拷走 `ffmpeg.exe` 而留下 DLL；pydub 从 PATH 启动 exe 时，DLL 必须仍在 exe 旁边。
- 多声道 wav 程序只取第一声道。需要单声道参考音时，在转完后说明声道数。

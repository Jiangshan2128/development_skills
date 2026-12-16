"""Convert mp3 files to 16-bit PCM wav with peasy-audio 0.2.1."""

import argparse
import os
import struct
import sys
import wave
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

DEFAULT_FFMPEG_BIN = Path(r"E:\aaa_Ada\project\FFmpeg\bin")
REQUIRED_PEASY = "0.2.1"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert mp3 to 16-bit PCM wav via peasy-audio")
    parser.add_argument("source", help="mp3 file or a directory of mp3 files")
    parser.add_argument(
        "--ffmpeg-bin",
        default=os.environ.get("AD_FFMPEG_BIN", str(DEFAULT_FFMPEG_BIN)),
        help="directory containing ffmpeg.exe and ffprobe.exe",
    )
    return parser.parse_args()


def require_tools(bin_dir: Path) -> None:
    missing = [name for name in ("ffmpeg.exe", "ffprobe.exe") if not (bin_dir / name).is_file()]
    if missing:
        raise SystemExit(
            f"缺少 {', '.join(missing)}：{bin_dir}\n"
            "使用含 ffmpeg.exe 与 ffprobe.exe 的 bin 目录，不要用 FFmpeg 源码树。"
        )


def require_peasy() -> None:
    try:
        installed = version("peasy-audio")
    except PackageNotFoundError:
        installed = None
    if installed != REQUIRED_PEASY:
        raise SystemExit(
            f"需要 peasy-audio=={REQUIRED_PEASY}，当前是 {installed or '未安装'}。\n"
            '请先执行: python -m pip install "peasy-audio==0.2.1"'
        )


def collect_mp3(source: Path) -> list[Path]:
    if source.is_file():
        if source.suffix.lower() != ".mp3":
            raise SystemExit(f"不是 mp3: {source}")
        return [source]
    if source.is_dir():
        files = sorted(source.glob("*.mp3"))
        if not files:
            raise SystemExit(f"目录里没有 mp3: {source}")
        return files
    raise SystemExit(f"找不到: {source}")


def wav_info(path: Path) -> tuple[int, int, int, int, float]:
    data = path.read_bytes()
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise SystemExit(f"不是 WAV: {path}")
    offset = 12
    tag = channels = rate = bits = None
    while offset + 8 <= len(data):
        chunk = data[offset : offset + 4]
        size = struct.unpack_from("<I", data, offset + 4)[0]
        if chunk == b"fmt " and size >= 16:
            tag, channels, rate, _, _, bits = struct.unpack_from("<HHIIHH", data, offset + 8)
            break
        offset += 8 + size + (size & 1)
    if tag is None:
        raise SystemExit(f"WAV 缺少 fmt: {path}")
    with wave.open(str(path), "rb") as handle:
        seconds = handle.getnframes() / float(handle.getframerate())
    return tag, channels, rate, bits, seconds


def convert_one(src: Path) -> None:
    from peasy_audio import convert

    dst = src.with_suffix(".wav")
    result = convert(src, target_format="wav")
    dst.write_bytes(result.data)
    tag, channels, rate, bits, seconds = wav_info(dst)
    print(
        f"{src.name} -> {dst}  {dst.stat().st_size} bytes  "
        f"tag={tag} {channels}ch {rate}Hz {bits}bit {seconds:.3f}s"
    )
    if tag != 1 or bits != 16:
        raise SystemExit(f"ZipVoice 只接受 16-bit PCM（tag=1, 16bit），当前 tag={tag} bits={bits}: {dst}")


def main() -> None:
    args = parse_args()
    bin_dir = Path(args.ffmpeg_bin)
    require_tools(bin_dir)
    require_peasy()
    os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")
    sources = collect_mp3(Path(args.source))
    print("peasy-audio", version("peasy-audio"))
    for src in sources:
        convert_one(src)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.exit(0)

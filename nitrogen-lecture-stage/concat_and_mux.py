# -*- coding: utf-8 -*-
"""Concatenate video chunks + mux full -16 LUFS loudnorm voiceover into final MP4."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

def resolve_ffmpeg() -> str:
    import shutil
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts", nargs="+", required=True, help="Ordered video-only MP4 parts")
    ap.add_argument("--audio", required=True, help="Full voiceover WAV path")
    ap.add_argument("--out", required=True, help="Final output MP4 path")
    args = ap.parse_args()

    out_mp4 = Path(args.out).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    list_file = out_mp4.with_suffix(".concat.txt")
    lines = []
    for p in args.parts:
        rp = str(Path(p).resolve()).replace("'", "'\\''")
        lines.append(f"file '{rp}'")
    list_file.write_text("\n".join(lines), encoding="utf-8")

    ffmpeg = resolve_ffmpeg()
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel", "error",
        "-f", "concat",
        "-safe", "0",
        "-i", str(list_file),
        "-i", str(Path(args.audio).resolve()),
        "-filter_complex", "[1:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-16:TP=-1.5:LRA=11[aout]",
        "-map", "0:v:0",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        sys.exit(f"FFmpeg concat/mux failed ({proc.returncode}):\n{proc.stderr}")

    print(json.dumps({
        "output": str(out_mp4),
        "size_mb": round(out_mp4.stat().st_size / (1024 * 1024), 2),
        "parts": len(args.parts),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()

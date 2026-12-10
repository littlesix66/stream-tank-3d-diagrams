# -*- coding: utf-8 -*-
"""Resumable chapter-aware batch Qwen3-TTS voiceover generator."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

import os

WORKSPACE_DIR = Path(__file__).resolve().parent.parent
TTS_DIR = Path(
    os.environ.get("QWEN3_TTS_VOICEOVER_DIR")
    or (WORKSPACE_DIR.parent / "qwen3-tts-voiceover")
)
if str(TTS_DIR) not in sys.path:
    sys.path.insert(0, str(TTS_DIR))

from media_utils import write_srt
from tts_tool import (
    DEFAULT_MODEL_DIR,
    VOICES_DIR,
    load_prompt_cache,
    load_tts_model,
    trim_silence,
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--voice", default="my_voice")
    ap.add_argument("--chapters", nargs="*", default=None, help="Only generate missing WAVs for these chapter IDs")
    ap.add_argument("--only", nargs="*", default=None, help="Only regenerate specific segment IDs")
    ap.add_argument("--force", action="store_true", help="Regenerate even if WAV exists")
    ap.add_argument("--no-stitch", action="store_true", help="Skip stitching full WAV (useful during partial chapter runs)")
    ap.add_argument("--temperature", type=float, default=0.9)
    ap.add_argument("--top-p", type=float, default=1.0)
    ap.add_argument("--repetition-penalty", type=float, default=1.05)
    ap.add_argument("--max-new-tokens", type=int, default=2048)
    args = ap.parse_args()

    raw = json.loads(Path(args.script).read_text(encoding="utf-8"))
    segments = raw["segments"] if isinstance(raw, dict) else raw
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    chap_set = set(args.chapters) if args.chapters else None
    only_set = set(args.only) if args.only else None

    to_gen = []
    for seg in segments:
        if chap_set is not None and seg.get("chapter") not in chap_set:
            continue
        if only_set is not None and seg["id"] not in only_set:
            continue
        seg_path = out_dir / f"{seg['id']}.wav"
        need = args.force or (only_set is not None) or (not seg_path.is_file()) or seg_path.stat().st_size < 1024
        if need:
            to_gen.append(seg)

    if to_gen:
        print(f"Loading Qwen3-TTS model to generate {len(to_gen)} segments...", flush=True)
        model = load_tts_model(DEFAULT_MODEL_DIR, device="cuda:0", dtype_name="bfloat16", attn_impl="sdpa")
        prompt_items = load_prompt_cache(VOICES_DIR / f"{args.voice}.pt", model.device)
        gen_kwargs = {
            "max_new_tokens": args.max_new_tokens,
            "temperature": args.temperature,
            "top_p": args.top_p,
            "repetition_penalty": args.repetition_penalty,
            "do_sample": True,
        }
        for idx, seg in enumerate(to_gen, start=1):
            print(f"[{idx}/{len(to_gen)}] Generating {seg['id']} ({seg.get('chapter','')})", flush=True)
            wavs, sr = model.generate_voice_clone(
                text=seg["text"],
                language=seg.get("language", "Chinese"),
                voice_clone_prompt=prompt_items,
                non_streaming_mode=True,
                **gen_kwargs,
            )
            wav = trim_silence(np.asarray(wavs[0], dtype=np.float32))
            seg_path = out_dir / f"{seg['id']}.wav"
            sf.write(str(seg_path), wav, int(sr))
            print(f"    -> saved {seg_path.name} ({wav.shape[0]/int(sr):.2f}s)", flush=True)
    else:
        print("All targeted segment WAVs already exist.", flush=True)

    if args.no_stitch:
        print("Skipping stitch (--no-stitch).", flush=True)
        return

    missing = [s["id"] for s in segments if not (out_dir / f"{s['id']}.wav").is_file()]
    if missing:
        print(f"Cannot stitch yet; {len(missing)} segments missing (e.g. {missing[:5]}).", flush=True)
        return

    manifest_segments = []
    combined_chunks = []
    cursor_sec = 0.0
    sample_rate = 24000

    for seg in segments:
        seg_path = out_dir / f"{seg['id']}.wav"
        wav, sr = sf.read(str(seg_path), dtype="float32")
        if wav.ndim > 1:
            wav = wav.mean(axis=1)
        sample_rate = int(sr)
        dur_sec = float(wav.shape[0]) / sample_rate
        start_sec = cursor_sec
        end_sec = start_sec + dur_sec
        gap_ms = int(seg.get("gap_ms", 300))

        manifest_segments.append({
            "id": seg["id"],
            "chapter": seg.get("chapter", ""),
            "text": seg["text"],
            "language": seg.get("language", "Chinese"),
            "wav_path": str(seg_path),
            "sample_rate": sample_rate,
            "duration_sec": round(dur_sec, 4),
            "start_sec": round(start_sec, 4),
            "end_sec": round(end_sec, 4),
            "gap_after_ms": gap_ms,
        })

        combined_chunks.append(wav)
        gap_sec = max(0, gap_ms) / 1000.0
        if gap_sec > 0:
            combined_chunks.append(np.zeros(int(round(gap_sec * sample_rate)), dtype=np.float32))
        cursor_sec = end_sec + gap_sec

    combined = np.concatenate(combined_chunks) if combined_chunks else np.zeros(0, dtype=np.float32)
    combined_wav_path = out_dir / "voiceover_full.wav"
    sf.write(str(combined_wav_path), combined, sample_rate)
    srt_path = combined_wav_path.with_suffix(".srt")
    write_srt(manifest_segments, srt_path)

    result = {
        "voice": args.voice,
        "model_dir": str(DEFAULT_MODEL_DIR),
        "sample_rate": sample_rate,
        "total_duration_sec": round(cursor_sec, 4),
        "combined_wav": str(combined_wav_path),
        "srt_path": str(srt_path),
        "segments": manifest_segments,
    }
    manifest_path = out_dir / "voiceover_manifest.json"
    manifest_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"DONE: {len(manifest_segments)} segments, total {cursor_sec:.2f}s ({cursor_sec/60:.2f} min) -> {combined_wav_path}", flush=True)


if __name__ == "__main__":
    main()

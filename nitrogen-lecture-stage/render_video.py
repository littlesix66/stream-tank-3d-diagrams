# -*- coding: utf-8 -*-
"""Deterministic 1080p voiceover video renderer (supports full or time-range rendering)."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import subprocess
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
STAGE_DIR = PROJECT_DIR / "stage"
OUTPUT_DIR = PROJECT_DIR / "output"


def resolve_ffmpeg() -> str:
    import shutil
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        super().end_headers()


def start_server(directory: Path):
    handler = partial(QuietHandler, directory=str(directory))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def pick_executable() -> str | None:
    for p in (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ):
        if Path(p).is_file():
            return p
    return None


def merge_timeline(script_path: Path, manifest_path: Path, out_timeline: Path) -> dict:
    script = json.loads(script_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    m_by_id = {s["id"]: s for s in manifest["segments"]}

    merged_segments = []
    for seg in script["segments"]:
        m = m_by_id.get(seg["id"])
        if not m:
            raise KeyError(f"Segment {seg['id']} missing in voiceover_manifest.json")
        item = dict(seg)
        item["start_sec"] = float(m["start_sec"])
        item["end_sec"] = float(m["end_sec"])
        item["duration_sec"] = float(m["duration_sec"])
        item["gap_after_ms"] = int(m["gap_after_ms"])
        merged_segments.append(item)

    timeline = {
        "project": script.get("project", ""),
        "chapters_meta": script.get("chapters_meta", []),
        "total_duration_sec": float(manifest["total_duration_sec"]),
        "combined_wav": manifest["combined_wav"],
        "segments": merged_segments,
    }
    out_timeline.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    return timeline


class PageWorker:
    _tl = threading.local()

    def __init__(self, url: str, vw: int, vh: int):
        self.url = url
        self.vw = vw
        self.vh = vh

    def _ensure(self):
        tl = PageWorker._tl
        if getattr(tl, "page", None) is not None:
            return tl
        from playwright.sync_api import sync_playwright

        tl.pw = sync_playwright().start()
        kwargs = {"headless": True, "args": ["--force-color-profile=srgb"]}
        exe = pick_executable()
        if exe:
            kwargs["executable_path"] = exe
        tl.browser = tl.pw.chromium.launch(**kwargs)
        tl.page = tl.browser.new_page(
            viewport={"width": self.vw, "height": self.vh},
            device_scale_factor=1,
        )
        tl.page.goto(self.url, wait_until="load", timeout=90000)
        tl.page.wait_for_function("window.__READY__ === true", timeout=90000)
        err = tl.page.evaluate("window.__ERROR__ || null")
        if err:
            raise RuntimeError("Stage init failed:\n" + err)
        return tl

    @classmethod
    def close_current(cls):
        tl = PageWorker._tl
        if getattr(tl, "page", None) is not None:
            try:
                tl.page.close()
                tl.browser.close()
                tl.pw.stop()
            except Exception:
                pass
            tl.page = None

    def render_chunk(self, indices: list[int], t0: float, fps: float, quality: int):
        tl = self._ensure()
        page = tl.page
        out = []
        for i in indices:
            t = t0 + i / fps
            page.evaluate("t => window.renderAt(t)", t)
            out.append((i, page.screenshot(type="jpeg", quality=quality)))
        return out

    def render_stills(self, times: list[tuple[str, float]], out_dir: Path):
        tl = self._ensure()
        page = tl.page
        out_dir.mkdir(parents=True, exist_ok=True)
        paths = []
        for name, t in times:
            page.evaluate("t => window.renderAt(t)", t)
            p = out_dir / f"{name}.png"
            page.screenshot(path=str(p), type="png")
            paths.append(p)
        return paths


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True, help="Script JSON path")
    ap.add_argument("--manifest", required=True, help="voiceover_manifest.json path")
    ap.add_argument("--out", required=True, help="Output MP4 path")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--quality", type=int, default=92)
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--preset", default="veryfast")
    ap.add_argument("--t0", type=float, default=0.0, help="Start second for range render")
    ap.add_argument("--t1", type=float, default=None, help="End second for range render")
    ap.add_argument("--video-only", action="store_true", help="Render video track only (for chunked concat)")
    ap.add_argument("--pick-ids", nargs="*", default=None, help="Segment IDs to snapshot")
    ap.add_argument("--stills-dir", default=None, help="Directory for preview stills")
    ap.add_argument("--stills-only", action="store_true", help="Only render keyframe PNG previews")
    args = ap.parse_args()

    script_path = Path(args.script).resolve()
    manifest_path = Path(args.manifest).resolve()
    timeline_path = STAGE_DIR / "timeline_data.json"
    timeline = merge_timeline(script_path, manifest_path, timeline_path)

    httpd, port = start_server(STAGE_DIR)
    url = f"http://127.0.0.1:{port}/stage.html"

    segs = timeline["segments"]
    pick_ids = args.pick_ids or ["c2_07", "c2_14", "c3_04", "c3_09", "c3_13", "c4_05", "c4_15", "c5_02", "c5_08", "c6_03", "c6_08", "c6_09"]
    still_times = []
    for pid in pick_ids:
        match = [s for s in segs if s["id"] == pid]
        if match:
            s = match[0]
            mid_t = s["start_sec"] + (s["end_sec"] - s["start_sec"]) * 0.72
            still_times.append((pid, mid_t))

    stills_out = Path(args.stills_dir).resolve() if args.stills_dir else (OUTPUT_DIR / "previews_full")
    if args.stills_only:
        w = PageWorker(url, 1920, 1080)
        paths = w.render_stills(still_times, stills_out)
        PageWorker.close_current()
        for p in paths:
            print("STILL:", p, flush=True)
        httpd.shutdown()
        return

    total_dur = float(timeline["total_duration_sec"])
    t0 = max(0.0, float(args.t0))
    t1 = total_dur if args.t1 is None else min(total_dur, float(args.t1))
    span = max(0.05, t1 - t0)

    fps = int(args.fps)
    total_frames = max(1, int(round(span * fps)))
    workers = max(1, min(int(args.workers), 8))
    audio_wav = Path(timeline["combined_wav"])
    out_mp4 = Path(args.out).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    ffmpeg = resolve_ffmpeg()
    print(f"Range: {t0:.3f}s -> {t1:.3f}s (span {span:.2f}s) | Frames: {total_frames} @ {fps}fps | Workers: {workers}", flush=True)
    print(f"Output: {out_mp4}", flush=True)

    ffmpeg_cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel", "error",
        "-f", "image2pipe",
        "-vcodec", "mjpeg",
        "-framerate", str(fps),
        "-i", "-",
    ]
    if args.video_only:
        ffmpeg_cmd.extend([
            "-map", "0:v:0",
            "-c:v", "libx264",
            "-preset", args.preset,
            "-crf", str(args.crf),
            "-pix_fmt", "yuv420p",
            "-r", str(fps),
            "-movflags", "+faststart",
            str(out_mp4),
        ])
    else:
        ffmpeg_cmd.extend([
            "-ss", f"{t0:.4f}",
            "-t", f"{span:.4f}",
            "-i", str(audio_wav),
            "-filter_complex", "[1:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-16:TP=-1.5:LRA=11[aout]",
            "-map", "0:v:0",
            "-map", "[aout]",
            "-c:v", "libx264",
            "-preset", args.preset,
            "-crf", str(args.crf),
            "-pix_fmt", "yuv420p",
            "-r", str(fps),
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", "48000",
            "-movflags", "+faststart",
            "-shortest",
            str(out_mp4),
        ])

    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    t_start = time.time()
    chunk_size = 30
    chunks = [list(range(i, min(i + chunk_size, total_frames))) for i in range(0, total_frames, chunk_size)]

    worker = PageWorker(url, 1920, 1080)
    done_frames = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(worker.render_chunk, ch, t0, fps, args.quality) for ch in chunks]
        for fut in futs:
            frames = fut.result()
            for _, jpeg_bytes in frames:
                proc.stdin.write(jpeg_bytes)
            done_frames += len(frames)
            if done_frames % 300 == 0 or done_frames == total_frames:
                el = time.time() - t_start
                rate = done_frames / max(0.01, el)
                print(f"Progress: {done_frames}/{total_frames} ({done_frames*100/total_frames:.1f}%) | {rate:.1f} fps | {el:.1f}s", flush=True)
        close_futs = [ex.submit(PageWorker.close_current) for _ in range(workers * 2)]
        for cf in close_futs:
            cf.result()

    proc.stdin.close()
    ret = proc.wait()
    httpd.shutdown()
    if ret != 0:
        sys.exit(f"FFmpeg exited with code {ret}")
    print(f"DONE in {time.time() - t_start:.1f}s -> {out_mp4} ({out_mp4.stat().st_size / (1024*1024):.2f} MB)", flush=True)


if __name__ == "__main__":
    main()

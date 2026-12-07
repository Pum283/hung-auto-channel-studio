from __future__ import annotations

import base64
import math
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

from app.audio import (
    WordTiming,
    build_sfx_track,
    ensure_default_audio_assets,
    synthesize_speech,
)
from app.db import get_video, log_activity, upsert_video
from app.media_fetcher import fetch_wikimedia_image
from app.motion_renderer import _build_chunks_for_scene, _find_browser_exe, _img_to_data_uri
from app.qa import run_qa_check

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "output"
TEMPLATE_V3_PATH = Path(__file__).resolve().parent / "motion_template_v3.html"


def render_documentary_v3(job: dict[str, Any]) -> dict[str, Any]:
    """
    V3 Mixed-Media Documentary & Tactical Engine (designed to run 100% on Cloud):
    - Fast 2.5s-4.5s visual beat pacing (8-12 beats per Short, ZERO static template bars)
    - Auto-fetches real Public Domain Wikimedia photography on the Cloud per beat
    - Vox/Johnny Harris paper clipping + highlighter sweep, hand-drawn SVG red ink circles,
      realistic iPhone alerts, AI terminal typing, editorial charts & full-bleed cinema hooks
    - Foley SFX (shutter, marker, ping, radar, boom, whoosh, pop, ding) + 112 BPM beat + Studio Voice EQ
    """
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    browser_exe = _find_browser_exe()
    audio_assets = ensure_default_audio_assets()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    video_id = job["id"]
    fmt = job.get("format", "vertical_9x16")
    width, height = (1080, 1920) if fmt == "vertical_9x16" else (1920, 1080)
    fps = int(job.get("fps", 30))
    voice = job.get("voice", "en-US-AndrewNeural")
    rate = job.get("rate", "+10%")
    accent_color = job.get("accent_color", "#FFD93D")
    bgm_volume = float(job.get("bgm_volume", 0.22))
    beats_in = job.get("beats") or job.get("scenes") or []
    if not beats_in:
        raise ValueError("V3 job must contain beats")

    upsert_video(
        {
            "id": video_id,
            "channel_id": job.get("channel_id", ""),
            "title": job.get("title", video_id),
            "description": job.get("description", ""),
            "hashtags": job.get("hashtags", []),
            "niche": job.get("niche", "documentary"),
            "format": fmt,
            "language": job.get("language", "en"),
            "voice": voice,
            "script_json": job,
            "status": "rendering",
        }
    )
    log_activity(video_id, "render_v3_start", f"Documentary V3 ({len(beats_in)} beats, {width}x{height}@{fps}fps)")

    final_video_path = OUTPUT_DIR / f"{video_id}.mp4"
    thumb_path = OUTPUT_DIR / f"{video_id}_thumb.png"

    with tempfile.TemporaryDirectory(prefix=f"doc_v3_{video_id}_") as tmp:
        tmp_dir = Path(tmp)
        timeline_beats: list[dict[str, Any]] = []
        voice_segments: list[Path] = []
        sfx_events: list[tuple[float, str, float]] = []
        cursor_t = 0.0

        for idx, b in enumerate(beats_in):
            narration = b["narration"].strip()
            pause_after = float(b.get("pause_after", 0.14))  # Tight viral pacing — zero dead air
            speech = synthesize_speech(
                text=narration,
                out_path_stem=tmp_dir / f"b_{idx:02d}",
                ffmpeg_exe=ffmpeg_exe,
                voice=voice,
                rate=rate,
            )
            seg_dur = speech.duration + pause_after
            seg_wav = tmp_dir / f"b_{idx:02d}_pad.wav"
            subprocess.run(
                [
                    ffmpeg_exe,
                    "-y",
                    "-i",
                    str(speech.audio_path),
                    "-af",
                    f"aresample=44100,aformat=channel_layouts=mono,apad=whole_dur={seg_dur:.3f}",
                    "-t",
                    f"{seg_dur:.3f}",
                    str(seg_wav),
                ],
                check=True,
                capture_output=True,
            )
            voice_segments.append(seg_wav)

            # Auto-fetch Public Domain photo on Cloud if media_query provided
            img_uri = ""
            if b.get("image_path") and Path(b["image_path"]).exists():
                img_uri = _img_to_data_uri(b["image_path"])
            elif b.get("media_query"):
                fetched = fetch_wikimedia_image(b["media_query"])
                if fetched:
                    img_uri = _img_to_data_uri(str(fetched))

            # Schedule realistic Foley SFX synced to beat type
            bt = b.get("beat_type", "cinema_hook")
            bd = b.get("data") or {}
            if idx == 0:
                sfx_events.append((0.02, "boom", 0.72))
            else:
                sfx_events.append((max(0.0, cursor_t - 0.05), "shutter" if idx % 2 == 1 else "whoosh", 0.62))

            if bt == "newspaper_highlight":
                sfx_events.append((cursor_t + 0.35, "marker", 0.68))
            elif bt == "stat_circle":
                sfx_events.append((cursor_t + 0.42, "marker", 0.60))
                sfx_events.append((cursor_t + 0.08, "boom", 0.45))
            elif bt == "phone_alerts":
                alerts = bd.get("alerts") or []
                step = (seg_dur * 0.68) / max(len(alerts), 1)
                for ai in range(len(alerts)):
                    sfx_events.append((cursor_t + ai * step + 0.12, "ping", 0.62))
            elif bt == "comparison_vs":
                sfx_events.append((cursor_t + min(1.0, seg_dur * 0.38) + 0.05, "ding", 0.60))
            elif bt == "ai_terminal":
                sfx_events.append((cursor_t + min(1.6, seg_dur * 0.55) + 0.04, "ding", 0.62))
            if b.get("sfx"):
                sfx_events.append((cursor_t + 0.08, b["sfx"], 0.62))

            timeline_beats.append(
                {
                    "start": round(cursor_t, 4),
                    "end": round(cursor_t + seg_dur, 4),
                    "beat_type": bt,
                    "data": bd,
                    "image_data_uri": img_uri,
                    "photo_opacity": b.get("photo_opacity"),
                    "chunks": _build_chunks_for_scene(speech.words, seg_dur),
                }
            )
            cursor_t += seg_dur

        total_duration = cursor_t
        total_frames = max(fps, int(math.ceil(total_duration * fps)))

        concat_txt = tmp_dir / "voice_concat.txt"
        concat_txt.write_text("\n".join(f"file '{p.as_posix()}'" for p in voice_segments), encoding="utf-8")
        voice_master = tmp_dir / "voice_master.wav"
        subprocess.run(
            [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(voice_master)],
            check=True,
            capture_output=True,
        )

        sfx_wav = build_sfx_track(sfx_events, total_duration, tmp_dir / "sfx_track.wav")
        bgm_path = audio_assets["bgm"]
        master_audio = tmp_dir / "master_audio.aac"
        fade_out_st = max(0.0, total_duration - 0.9)
        subprocess.run(
            [
                ffmpeg_exe,
                "-y",
                "-i",
                str(voice_master),
                "-i",
                str(sfx_wav),
                "-stream_loop",
                "-1",
                "-i",
                str(bgm_path),
                "-filter_complex",
                (
                    "[0:a]highpass=f=85,equalizer=f=240:t=q:w=1:g=2.2,equalizer=f=3600:t=q:w=1.2:g=3.6,"
                    "acompressor=threshold=-18dB:ratio=3:attack=5:release=60,volume=1.22,"
                    "aformat=sample_rates=44100:channel_layouts=stereo[vox];"
                    "[1:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=0.88[sfx];"
                    f"[2:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={bgm_volume:.3f},"
                    f"afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out_st:.3f}:d=0.9[bgm];"
                    "[vox][sfx][bgm]amix=inputs=3:duration=first:dropout_transition=2:normalize=0,"
                    "alimiter=limit=0.95[aout]"
                ),
                "-map",
                "[aout]",
                "-t",
                f"{total_duration:.3f}",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                str(master_audio),
            ],
            check=True,
            capture_output=True,
        )

        payload = {
            "width": width,
            "height": height,
            "fps": fps,
            "accent_color": accent_color,
            "beats": timeline_beats,
        }

        ff_proc = subprocess.Popen(
            [
                ffmpeg_exe,
                "-y",
                "-f",
                "image2pipe",
                "-vcodec",
                "mjpeg",
                "-framerate",
                str(fps),
                "-i",
                "-",
                "-i",
                str(master_audio),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "copy",
                "-shortest",
                "-movflags",
                "+faststart",
                str(final_video_path),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        assert ff_proc.stdin is not None

        thumb_idx = min(total_frames - 1, int(fps * 0.7))
        with sync_playwright() as p:
            launch_kwargs: dict[str, Any] = {
                "headless": True,
                "args": ["--no-sandbox", "--disable-gpu-sandbox", "--hide-scrollbars", "--mute-audio"],
            }
            if browser_exe:
                launch_kwargs["executable_path"] = browser_exe
            browser = p.chromium.launch(**launch_kwargs)
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.goto(TEMPLATE_V3_PATH.as_uri(), wait_until="load")
            page.evaluate("(d) => window.initTimeline(d)", payload)
            cdp = page.context.new_cdp_session(page)

            for f_idx in range(total_frames):
                page.evaluate("([t, fi]) => window.renderAt(t, fi)", [f_idx / fps, f_idx])
                shot = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 92})
                ff_proc.stdin.write(base64.b64decode(shot["data"]))
                if f_idx == thumb_idx:
                    png = cdp.send("Page.captureScreenshot", {"format": "png"})
                    thumb_path.write_bytes(base64.b64decode(png["data"]))
            browser.close()

        ff_proc.stdin.close()
        err = ff_proc.stderr.read().decode("utf-8", errors="ignore") if ff_proc.stderr else ""
        if ff_proc.wait() != 0:
            log_activity(video_id, "render_v3_error", err[-800:])
            raise RuntimeError(f"FFmpeg V3 failed:\n{err[-1000:]}")

    rec = upsert_video(
        {
            "id": video_id,
            "channel_id": job.get("channel_id", ""),
            "title": job.get("title", video_id),
            "description": job.get("description", ""),
            "hashtags": job.get("hashtags", []),
            "niche": job.get("niche", "documentary"),
            "format": fmt,
            "language": job.get("language", "en"),
            "voice": voice,
            "script_json": job,
            "video_path": str(final_video_path),
            "thumbnail_path": str(thumb_path),
            "duration_sec": round(total_duration, 2),
            "status": "pending_review",
        }
    )
    log_activity(video_id, "render_v3_complete", f"Rendered V3 {total_duration:.1f}s -> {final_video_path.name}")
    run_qa_check(video_id)
    return get_video(video_id) or rec

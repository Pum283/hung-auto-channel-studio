from __future__ import annotations

import base64
import math
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

from app.audio import build_sfx_track, ensure_default_audio_assets, synthesize_speech
from app.db import get_video, log_activity, upsert_video
from app.motion_renderer import _build_chunks_for_scene, _find_browser_exe
from app.qa import run_qa_check

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "output"
MAP_V6_HTML = Path(__file__).resolve().parent / "tactical_map_v6.html"


def render_tactical_map_v6(job: dict[str, Any]) -> dict[str, Any]:
    """
    Engine V6 (tactical_map_v6) — Real In-Game Satellite Map Flyover Engine:
    - Uses 100% REAL high-res in-game satellite map (e.g. Zero Dam 1482x1440), ZERO fake SVG boxes!
    - Smooth 2.5D camera pan & zoom directly onto real buildings/roads + animated neon tactical routes
    - Strict YouTube Shorts Safe Zones (Top >= 235px, Bottom >= 455px, Right >= 155px)
    - Fast direct JPEG pipe into FFmpeg (~2.5 min on GitHub Cloud, 0% local PC CPU)
    """
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    browser_exe = _find_browser_exe()
    audio_assets = ensure_default_audio_assets()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    video_id = job["id"]
    fmt = job.get("format", "vertical_9x16")
    width, height = (1080, 1920) if fmt == "vertical_9x16" else (1920, 1080)
    fps = int(job.get("fps", 30))
    voice = job.get("voice", "vi-VN-NamMinhNeural")
    rate = job.get("rate", "+20%")
    bgm_volume = float(job.get("bgm_volume", 0.22))
    shots_in = job.get("shots") or []
    if len(shots_in) < 12:
        raise ValueError(f"tactical_map_v6 requires >= 12 rapid map cuts (got {len(shots_in)})")

    map_rel = job.get("map_image") or "assets/delta_force_real/zerodam_pure_map.jpg"
    map_path = PROJECT_ROOT / map_rel
    if not map_path.exists():
        raise FileNotFoundError(f"Real game map image not found: {map_path}")
    map_uri = "data:image/jpeg;base64," + base64.b64encode(map_path.read_bytes()).decode("ascii")

    upsert_video(
        {
            "id": video_id,
            "channel_id": job.get("channel_id", ""),
            "title": job.get("title", video_id),
            "description": job.get("description", ""),
            "hashtags": job.get("hashtags", []),
            "niche": job.get("niche", "delta_force_real_map"),
            "format": fmt,
            "language": job.get("language", "vi"),
            "voice": voice,
            "script_json": job,
            "status": "rendering",
        }
    )
    log_activity(video_id, "render_v6_start", f"Tactical Real-Map V6 ({len(shots_in)} cuts on {map_path.name})")

    final_video_path = OUTPUT_DIR / f"{video_id}.mp4"
    thumb_path = OUTPUT_DIR / f"{video_id}_thumb.png"

    with tempfile.TemporaryDirectory(prefix=f"map_v6_{video_id}_") as tmp:
        tmp_dir = Path(tmp)
        voice_segments: list[Path] = []
        timeline_shots: list[dict[str, Any]] = []
        sfx_events: list[tuple[float, str, float]] = []
        cursor_t = 0.0

        for idx, sh in enumerate(shots_in):
            narration = sh["narration"].strip()
            pause_after = float(sh.get("pause_after", 0.05))
            speech = synthesize_speech(
                text=narration,
                out_path_stem=tmp_dir / f"s_{idx:02d}",
                ffmpeg_exe=ffmpeg_exe,
                voice=voice,
                rate=rate,
            )
            seg_dur = max(1.15, speech.duration + pause_after)
            seg_wav = tmp_dir / f"s_{idx:02d}_pad.wav"
            subprocess.run(
                [
                    ffmpeg_exe, "-y", "-i", str(speech.audio_path),
                    "-af", f"aresample=44100,aformat=channel_layouts=mono,apad=whole_dur={seg_dur:.3f}",
                    "-t", f"{seg_dur:.3f}", str(seg_wav),
                ],
                check=True,
                capture_output=True,
            )
            voice_segments.append(seg_wav)

            if idx == 0:
                sfx_events.append((0.02, "boom", 0.72))
            elif sh.get("sfx"):
                sfx_events.append((max(0.0, cursor_t - 0.02), sh["sfx"], 0.65))
            elif sh.get("routes"):
                sfx_events.append((cursor_t + 0.06, "radar", 0.58))
            elif sh.get("zones"):
                sfx_events.append((cursor_t + 0.04, "ping", 0.62))
            else:
                sfx_events.append((max(0.0, cursor_t - 0.02), "whoosh" if idx % 2 == 0 else "shutter", 0.45))

            timeline_shots.append(
                {
                    "start": round(cursor_t, 4),
                    "end": round(cursor_t + seg_dur, 4),
                    "tag": sh.get("tag", "BẢN ĐỒ THẬT • ZERO DAM"),
                    "headline": sh.get("headline", ""),
                    "sub": sh.get("sub", ""),
                    "accent": sh.get("accent", "#4ade80"),
                    "cam_from": sh.get("cam_from", [740, 720, 1.35]),
                    "cam_to": sh.get("cam_to", [740, 720, 1.55]),
                    "routes": sh.get("routes", []),
                    "zones": sh.get("zones", []),
                    "pins": sh.get("pins", []),
                    "chunks": _build_chunks_for_scene(speech.words, seg_dur),
                }
            )
            cursor_t += seg_dur

        total_duration = cursor_t
        total_frames = max(fps, int(math.ceil(total_duration * fps)))

        aconcat = tmp_dir / "voice_concat.txt"
        aconcat.write_text("\n".join(f"file '{p.as_posix()}'" for p in voice_segments), encoding="utf-8")
        voice_master = tmp_dir / "voice_master.wav"
        subprocess.run(
            [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(aconcat), "-c", "copy", str(voice_master)],
            check=True,
            capture_output=True,
        )
        sfx_wav = build_sfx_track(sfx_events, total_duration, tmp_dir / "sfx_track.wav")
        master_audio = tmp_dir / "master_audio.aac"
        fade_out_st = max(0.0, total_duration - 0.8)
        subprocess.run(
            [
                ffmpeg_exe, "-y",
                "-i", str(voice_master),
                "-i", str(sfx_wav),
                "-stream_loop", "-1", "-i", str(audio_assets["bgm"]),
                "-filter_complex",
                (
                    "[0:a]highpass=f=85,equalizer=f=240:t=q:w=1:g=2.2,equalizer=f=3600:t=q:w=1.2:g=3.6,"
                    "acompressor=threshold=-18dB:ratio=3:attack=5:release=60,volume=1.24,"
                    "aformat=sample_rates=44100:channel_layouts=stereo[vox];"
                    "[1:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=0.88[sfx];"
                    f"[2:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={bgm_volume:.3f},"
                    f"afade=t=in:st=0:d=0.35,afade=t=out:st={fade_out_st:.3f}:d=0.8[bgm];"
                    "[vox][sfx][bgm]amix=inputs=3:duration=first:dropout_transition=2:normalize=0,"
                    "alimiter=limit=0.95[aout]"
                ),
                "-map", "[aout]",
                "-t", f"{total_duration:.3f}",
                "-c:a", "aac", "-b:a", "192k",
                str(master_audio),
            ],
            check=True,
            capture_output=True,
        )

        ff_log_path = tmp_dir / "ffmpeg_v6.log"
        ff_log_fh = ff_log_path.open("wb")
        ff_proc = subprocess.Popen(
            [
                ffmpeg_exe, "-y",
                "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
                "-i", str(master_audio),
                "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
                "-c:a", "copy", "-shortest", "-movflags", "+faststart",
                str(final_video_path),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=ff_log_fh,
        )

        payload = {
            "total_duration": total_duration,
            "map_data_uri": map_uri,
            "shots": timeline_shots,
        }

        with sync_playwright() as p:
            launch_kwargs: dict[str, Any] = {
                "headless": True,
                "args": ["--no-sandbox", "--disable-dev-shm-usage"],
            }
            if browser_exe:
                launch_kwargs["executable_path"] = browser_exe
            browser = p.chromium.launch(**launch_kwargs)
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.goto(MAP_V6_HTML.resolve().as_uri(), wait_until="load")
            page.evaluate("payload => window.initTacticalMapV6(payload)", payload)

            assert ff_proc.stdin is not None
            for frame_idx in range(total_frames):
                t = frame_idx / fps
                page.evaluate("t => window.renderMapFrameV6(t)", t)
                jpg_bytes = page.screenshot(type="jpeg", quality=90)
                ff_proc.stdin.write(jpg_bytes)
            ff_proc.stdin.close()
            browser.close()

        ret = ff_proc.wait()
        ff_log_fh.close()
        if ret != 0:
            err_tail = ff_log_path.read_text(encoding="utf-8", errors="ignore")[-1200:]
            raise RuntimeError(f"FFmpeg V6 failed (code {ret}): {err_tail}")

    subprocess.run(
        [ffmpeg_exe, "-y", "-ss", "0.60", "-i", str(final_video_path), "-vframes", "1", str(thumb_path)],
        check=True,
        capture_output=True,
    )

    upsert_video(
        {
            "id": video_id,
            "channel_id": job.get("channel_id", ""),
            "title": job.get("title", video_id),
            "description": job.get("description", ""),
            "hashtags": job.get("hashtags", []),
            "niche": job.get("niche", "delta_force_real_map"),
            "format": fmt,
            "language": job.get("language", "vi"),
            "voice": voice,
            "script_json": job,
            "video_path": str(final_video_path),
            "thumbnail_path": str(thumb_path),
            "duration_sec": round(total_duration, 2),
            "status": "pending_review",
        }
    )
    log_activity(video_id, "render_v6_complete", f"Tactical Real-Map V6 rendered {total_duration:.1f}s ({len(shots_in)} cuts)")
    run_qa_check(video_id)
    return get_video(video_id) or {}

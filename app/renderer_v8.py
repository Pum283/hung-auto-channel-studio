from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

from app.audio import build_sfx_track, ensure_default_audio_assets, synthesize_speech
from app.db import get_video, log_activity, upsert_video
from app.media_fetcher_v4 import probe_video_duration
from app.motion_renderer import _build_chunks_for_scene, _find_browser_exe
from app.qa import run_qa_check

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "output"
OVERLAY_V8_PATH = Path(__file__).resolve().parent / "overlay_v8_gunsmith.html"


def render_gunsmith_100d_v8(job: dict[str, Any]) -> dict[str, Any]:
    """
    Engine V8 (gunsmith_100d_v8) — 100-Day Real Gunplay Build Series Engine:
    - Uses 100% REAL IN-GAME FOOTAGE OF THAT EXACT WEAPON (verified clip per episode!)
    - Rapid 14-16 cuts (<= 3.3s/cut) with punch-zoom, impact shake, vivid color grading
    - Strict YouTube Shorts Safe Zones (Top >= 235px, Bottom >= 455px, Right >= 155px)
    - Center 50% stays 100% open so real weapon shooting & crosshair action shines!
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
    rate = job.get("rate", "+24%")
    accent_color = job.get("accent_color", "#FFE600")
    bgm_volume = float(job.get("bgm_volume", 0.22))
    shots_in = job.get("shots") or []
    if len(shots_in) < 12:
        raise ValueError(f"gunsmith_100d_v8 requires >= 12 rapid cuts (got {len(shots_in)})")

    clip_rel = job.get("gameplay_clip") or ""
    clip_path = PROJECT_ROOT / clip_rel
    if not clip_path.exists():
        raise FileNotFoundError(f"Exact gun gameplay clip missing: {clip_path}")
    clip_dur = max(10.0, probe_video_duration(clip_path, ffmpeg_exe))

    upsert_video(
        {
            "id": video_id,
            "channel_id": job.get("channel_id", ""),
            "title": job.get("title", video_id),
            "description": job.get("description", ""),
            "hashtags": job.get("hashtags", []),
            "niche": job.get("niche", "delta_force_gunsmith_100d"),
            "format": fmt,
            "language": job.get("language", "vi"),
            "voice": voice,
            "script_json": job,
            "status": "rendering",
        }
    )
    log_activity(video_id, "render_v8_start", f"Gunsmith 100D V8 ({len(shots_in)} cuts on {clip_path.name})")

    final_video_path = OUTPUT_DIR / f"{video_id}.mp4"
    thumb_path = OUTPUT_DIR / f"{video_id}_thumb.png"

    with tempfile.TemporaryDirectory(prefix=f"gun_v8_{video_id}_") as tmp:
        tmp_dir = Path(tmp)
        voice_segments: list[Path] = []
        shot_clips: list[Path] = []
        timeline_shots: list[dict[str, Any]] = []
        sfx_events: list[tuple[float, str, float]] = []
        cursor_t = 0.0

        for idx, sh in enumerate(shots_in):
            narration = sh["narration"].strip()
            pause_after = float(sh.get("pause_after", 0.04))
            speech = synthesize_speech(
                text=narration,
                out_path_stem=tmp_dir / f"s_{idx:02d}",
                ffmpeg_exe=ffmpeg_exe,
                voice=voice,
                rate=rate,
            )
            seg_dur = max(1.1, speech.duration + pause_after)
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

            # Slice distinct action segment from the EXACT weapon's real gameplay clip!
            if "clip_offset" in sh:
                off = float(sh["clip_offset"]) % max(1.0, clip_dur - seg_dur - 0.5)
            else:
                usable = max(1.0, clip_dur - seg_dur - 1.5)
                off = round((idx * (usable / max(1, len(shots_in)))) % usable, 2)

            cam_fx = sh.get("cam_fx", "drift")
            crop_bot = float(job.get("source_crop_bottom", 0.0))
            pre_crop = f"crop=iw:ih*{1.0 - crop_bot:.3f}:0:0," if 0.01 <= crop_bot <= 0.40 else ""
            if cam_fx == "shake_hit":
                sc_crop = (
                    f"{pre_crop}scale=1160:2062:force_original_aspect_ratio=increase,"
                    "crop=1080:1920:"
                    "x='(iw-1080)/2 + if(lt(t,0.25), 24*sin(90*t)*(1-t/0.25), 0)':"
                    "y='(ih-1920)/2 + if(lt(t,0.25), 18*cos(85*t)*(1-t/0.25), 0)'"
                )
            else:
                sc_crop = (
                    f"{pre_crop}scale=1140:2026:force_original_aspect_ratio=increase,"
                    "crop=1080:1920:"
                    "x='(iw-1080)/2 + 18*sin(2*PI*t/3.0)':"
                    "y='(ih-1920)/2 + 10*cos(2*PI*t/3.2)'"
                )

            c_out = tmp_dir / f"clip_{idx:02d}.mp4"
            subprocess.run(
                [
                    ffmpeg_exe, "-y",
                    "-stream_loop", "-1", "-ss", f"{off:.2f}", "-i", str(clip_path),
                    "-vf", f"{sc_crop},eq=contrast=1.06:saturation=1.22:brightness=0.14:gamma=1.42,setsar=1,fps={fps},format=yuv420p",
                    "-t", f"{seg_dur:.3f}", "-an",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                    str(c_out),
                ],
                check=True,
                capture_output=True,
            )
            shot_clips.append(c_out)

            ov = sh.get("overlay", "card")
            if idx == 0:
                sfx_events.append((0.02, "boom", 0.72))
            elif ov == "code_box":
                sfx_events.append((cursor_t + 0.05, "ding", 0.72))
            elif ov == "stamp":
                sfx_events.append((cursor_t + 0.04, "boom", 0.68))
            else:
                sfx_events.append((max(0.0, cursor_t - 0.02), "whoosh" if idx % 2 == 0 else "shutter", 0.45))

            timeline_shots.append(
                {
                    "start": round(cursor_t, 4),
                    "end": round(cursor_t + seg_dur, 4),
                    "overlay": ov,
                    "data": sh.get("data") or {},
                    "flash": bool(sh.get("flash", idx > 0 and idx % 4 == 0)),
                    "chunks": _build_chunks_for_scene(speech.words, seg_dur),
                }
            )
            cursor_t += seg_dur

        total_duration = cursor_t
        total_frames = max(fps, int(math.ceil(total_duration * fps)))

        vconcat = tmp_dir / "vconcat.txt"
        vconcat.write_text("\n".join(f"file '{p.as_posix()}'" for p in shot_clips), encoding="utf-8")
        base_video = tmp_dir / "base_video.mp4"
        subprocess.run(
            [
                ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(vconcat),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-r", str(fps), "-pix_fmt", "yuv420p",
                str(base_video),
            ],
            check=True,
            capture_output=True,
        )

        aconcat = tmp_dir / "aconcat.txt"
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

        ff_log_path = tmp_dir / "ffmpeg_v8.log"
        ff_log_fh = ff_log_path.open("wb")
        ff_proc = subprocess.Popen(
            [
                ffmpeg_exe, "-y",
                "-i", str(base_video),
                "-f", "image2pipe", "-vcodec", "png", "-r", str(fps), "-i", "-",
                "-i", str(master_audio),
                "-filter_complex", "[0:v][1:v]overlay=0:0:shortest=1,format=yuv420p[vout]",
                "-map", "[vout]", "-map", "2:a",
                "-c:v", "libx264", "-preset", "fast", "-crf", "20",
                "-c:a", "copy", "-shortest", "-movflags", "+faststart",
                str(final_video_path),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=ff_log_fh,
        )

        payload = {
            "total_duration": total_duration,
            "accent_color": accent_color,
            "series_badge": job.get("series_badge", "NGÀY 01/100"),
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
            page.goto(OVERLAY_V8_PATH.resolve().as_uri(), wait_until="load")
            page.evaluate("payload => window.initGunsmithV8(payload)", payload)

            assert ff_proc.stdin is not None
            for frame_idx in range(total_frames):
                t = frame_idx / fps
                page.evaluate("t => window.renderGunsmithFrameV8(t)", t)
                png_bytes = page.screenshot(type="png", omit_background=True)
                ff_proc.stdin.write(png_bytes)
            ff_proc.stdin.close()
            browser.close()

        ret = ff_proc.wait()
        ff_log_fh.close()
        if ret != 0:
            err_tail = ff_log_path.read_text(encoding="utf-8", errors="ignore")[-1200:]
            raise RuntimeError(f"FFmpeg V8 failed (code {ret}): {err_tail}")

    subprocess.run(
        [ffmpeg_exe, "-y", "-ss", "0.55", "-i", str(final_video_path), "-vframes", "1", str(thumb_path)],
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
            "niche": job.get("niche", "delta_force_gunsmith_100d"),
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
    log_activity(video_id, "render_v8_complete", f"Gunsmith 100D V8 rendered {total_duration:.1f}s ({len(shots_in)} cuts)")
    run_qa_check(video_id)
    return get_video(video_id) or {}

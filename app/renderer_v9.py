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
from app.media_fetcher_v4 import probe_video_duration
from app.motion_renderer import _build_chunks_for_scene, _find_browser_exe
from app.qa import run_qa_check

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "output"
OVERLAY_V9_PATH = Path(__file__).resolve().parent / "overlay_v9_viral.html"


def _file_to_data_uri(path: Path) -> str:
    raw = path.read_bytes()
    ext = path.suffix.lower().lstrip(".")
    mime = "image/png" if ext == "png" else "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def render_viral_poster_v9(job: dict[str, Any]) -> dict[str, Any]:
    """
    Engine V9 (viral_poster_v9) — High-CTR Viral Gaming Shorts Engine:
    - Bakes an EXPLOSIVE 9:16 full-bleed viral poster cover into frames 0..13 (0.00s - 0.45s)
      so YouTube Shorts displays a jaw-dropping, high-CTR thumbnail automatically!
    - Also exports that exact frame 0.15s poster as `<id>_thumb.png`.
    - Slams straight into punchy, high-contrast real in-game weapon footage (zero gray haze!),
      giant tilted comic/gaming typography, animated stat bars, glowing share code, and 70px Hormozi captions.
    - Strict YouTube Shorts Safe Zones (Top >= 235px, Bottom >= 455px, Right >= 155px).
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
    rate = job.get("rate", "+25%")
    accent_color = job.get("accent_color", "#FFE600")
    bgm_volume = float(job.get("bgm_volume", 0.24))
    poster_dur = float(job.get("poster_duration", 0.45))

    shots_in = job.get("shots") or []
    if len(shots_in) < 12:
        raise ValueError(f"viral_poster_v9 requires >= 12 rapid cuts (got {len(shots_in)})")

    clip_rel = job.get("gameplay_clip") or ""
    clip_path = PROJECT_ROOT / clip_rel
    if not clip_path.exists():
        raise FileNotFoundError(f"Exact gun gameplay clip missing: {clip_path}")
    clip_dur = max(10.0, probe_video_duration(clip_path, ffmpeg_exe))

    poster_cfg = dict(job.get("poster") or {})
    cover_rel = poster_cfg.get("image") or ""
    cover_path = PROJECT_ROOT / cover_rel
    if not cover_path.exists():
        raise FileNotFoundError(f"Viral 9:16 poster cover art missing: {cover_path}")
    poster_cfg["bg_data_uri"] = _file_to_data_uri(cover_path)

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
    log_activity(video_id, "render_v9_start", f"Viral Poster V9 ({len(shots_in)} cuts + baked 9:16 cover)")

    final_video_path = OUTPUT_DIR / f"{video_id}.mp4"
    thumb_path = OUTPUT_DIR / f"{video_id}_thumb.png"

    with tempfile.TemporaryDirectory(prefix=f"viral_v9_{video_id}_") as tmp:
        tmp_dir = Path(tmp)
        voice_segments: list[Path] = []
        shot_clips: list[Path] = []
        timeline_shots: list[dict[str, Any]] = []
        sfx_events: list[tuple[float, str, float]] = [(0.01, "boom", 0.85)]

        # Prepend silent audio + cover base video for poster_dur (0.45s)
        poster_wav = tmp_dir / "poster_silence.wav"
        subprocess.run(
            [
                ffmpeg_exe, "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                "-t", f"{poster_dur:.3f}", str(poster_wav),
            ],
            check=True,
            capture_output=True,
        )
        voice_segments.append(poster_wav)

        poster_vid = tmp_dir / "clip_poster.mp4"
        subprocess.run(
            [
                ffmpeg_exe, "-y", "-loop", "1", "-i", str(cover_path),
                "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1,fps={fps},format=yuv420p",
                "-t", f"{poster_dur:.3f}", "-an",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                str(poster_vid),
            ],
            check=True,
            capture_output=True,
        )
        shot_clips.append(poster_vid)

        cursor_t = 0.0
        crop_bot = float(job.get("source_crop_bottom", 0.0))
        pre_crop = f"crop=iw:ih*{1.0 - crop_bot:.3f}:0:0," if 0.01 <= crop_bot <= 0.40 else ""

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

            if "clip_offset" in sh:
                off = float(sh["clip_offset"]) % max(1.0, clip_dur - seg_dur - 0.5)
            else:
                usable = max(1.0, clip_dur - seg_dur - 1.5)
                off = round((idx * (usable / max(1, len(shots_in)))) % usable, 2)

            cam_fx = sh.get("cam_fx", "drift")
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
            # Punchy vibrant eSports grading: crisp contrast & color without washed-out gray haze!
            subprocess.run(
                [
                    ffmpeg_exe, "-y",
                    "-stream_loop", "-1", "-ss", f"{off:.2f}", "-i", str(clip_path),
                    "-vf", f"{sc_crop},eq=contrast=1.18:saturation=1.32:brightness=0.06:gamma=1.18,setsar=1,fps={fps},format=yuv420p",
                    "-t", f"{seg_dur:.3f}", "-an",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                    str(c_out),
                ],
                check=True,
                capture_output=True,
            )
            shot_clips.append(c_out)

            ov = sh.get("overlay", "card")
            abs_t = poster_dur + cursor_t
            if idx == 0:
                sfx_events.append((abs_t + 0.01, "whoosh", 0.72))
            elif ov == "code_box":
                sfx_events.append((abs_t + 0.05, "ding", 0.75))
            elif ov == "stamp":
                sfx_events.append((abs_t + 0.04, "boom", 0.72))
            else:
                sfx_events.append((max(0.0, abs_t - 0.02), "whoosh" if idx % 2 == 0 else "shutter", 0.48))

            timeline_shots.append(
                {
                    "start": round(cursor_t, 4),
                    "end": round(cursor_t + seg_dur, 4),
                    "overlay": ov,
                    "data": sh.get("data") or {},
                    "flash": bool(sh.get("flash", idx == 0 or (idx > 0 and idx % 4 == 0))),
                    "chunks": _build_chunks_for_scene(speech.words, seg_dur),
                }
            )
            cursor_t += seg_dur

        gameplay_duration = cursor_t
        total_duration = poster_dur + gameplay_duration
        total_frames = max(fps, int(math.ceil(total_duration * fps)))

        vconcat = tmp_dir / "vconcat.txt"
        vconcat.write_text("\n".join(f"file '{p.as_posix()}'" for p in shot_clips), encoding="utf-8")
        base_video = tmp_dir / "base_video.mp4"
        subprocess.run(
            [
                ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(vconcat),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-r", str(fps), "-pix_fmt", "yuv420p",
                str(base_video),
            ],
            check=True,
            capture_output=True,
        )

        aconcat = tmp_dir / "aconcat.txt"
        aconcat.write_text("\n".join(f"file '{p.as_posix()}'" for p in voice_segments), encoding="utf-8")
        voice_wav = tmp_dir / "voice_full.wav"
        subprocess.run(
            [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(aconcat), "-c", "copy", str(voice_wav)],
            check=True,
            capture_output=True,
        )
        sfx_wav = build_sfx_track(sfx_events, total_duration, tmp_dir / "sfx_track.wav")
        master_audio = tmp_dir / "master_audio.aac"
        fade_out_st = max(0.0, total_duration - 0.8)
        subprocess.run(
            [
                ffmpeg_exe, "-y",
                "-i", str(voice_wav),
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

        payload = {
            "poster_duration": poster_dur,
            "gameplay_duration": gameplay_duration,
            "accent_color": accent_color,
            "series_badge": job.get("series_badge", "DELTA FORCE"),
            "poster": poster_cfg,
            "shots": timeline_shots,
        }

        ff_err_log = tmp_dir / "ffmpeg_v9_err.log"
        with sync_playwright() as p:
            launch_kwargs: dict[str, Any] = {
                "headless": True,
                "args": ["--no-sandbox", "--disable-dev-shm-usage"],
            }
            if browser_exe:
                launch_kwargs["executable_path"] = browser_exe
            browser = p.chromium.launch(**launch_kwargs)
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.goto(OVERLAY_V9_PATH.resolve().as_uri(), wait_until="load")
            page.evaluate("d => window.initVideo(d)", payload)

            # Save high-CTR 9:16 viral poster thumbnail from t=0.15s!
            page.evaluate("t => window.renderAtTime(t)", 0.15)
            page.screenshot(path=str(thumb_path), type="png", omit_background=False)

            cmd = [
                ffmpeg_exe, "-y",
                "-i", str(base_video),
                "-f", "image2pipe", "-vcodec", "png", "-r", str(fps), "-i", "-",
                "-i", str(master_audio),
                "-filter_complex", "[0:v][1:v]overlay=0:0:shortest=1,format=yuv420p[vout]",
                "-map", "[vout]", "-map", "2:a",
                "-c:v", "libx264", "-preset", "fast", "-crf", "19",
                "-c:a", "copy", "-shortest", "-movflags", "+faststart",
                str(final_video_path),
            ]
            with ff_err_log.open("wb") as err_fp:
                ff_proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_fp)
                assert ff_proc.stdin is not None
                try:
                    for frame_idx in range(total_frames):
                        t = frame_idx / fps
                        page.evaluate("t => window.renderAtTime(t)", t)
                        png_bytes = page.screenshot(type="png", omit_background=True)
                        try:
                            ff_proc.stdin.write(png_bytes)
                        except BrokenPipeError:
                            break
                finally:
                    try:
                        ff_proc.stdin.close()
                    except Exception:
                        pass
                rc = ff_proc.wait()
            browser.close()

        if rc != 0:
            err_tail = ff_err_log.read_text(encoding="utf-8", errors="ignore")[-1500:]
            raise RuntimeError(f"FFmpeg V9 failed (code {rc}): {err_tail}")

    upsert_video(
        {
            "id": video_id,
            "video_path": str(final_video_path),
            "thumbnail_path": str(thumb_path),
            "duration_sec": round(total_duration, 2),
            "status": "qa_pending",
        }
    )
    qa_report = run_qa_check(video_id)
    log_activity(video_id, "render_v9_done", f"Viral Poster V9 {total_duration:.1f}s | QA={qa_report['score']}/100")
    return get_video(video_id) or {"id": video_id, "video_path": str(final_video_path), "qa_score": qa_report["score"]}

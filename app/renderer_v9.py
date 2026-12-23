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

# Câu miễn trừ ở đầu video cho kênh Delta Force (A/B) — Proxima Beta EULA Phụ lục C-1 "Streaming Policy" bắt buộc
# (Quản lý 23/12; team/research/nguon_hinh_chinh_thuc_df.md mục 2.1). Dòng chữ nhỏ ngay trên vùng giao diện Shorts
# trong DISCLAIMER_DURATION giây đầu; phụ đề được nâng lên trong lúc đó (overlay_v9_viral.html).
# Job: "disclaimer": false → tắt; "disclaimer": "<chữ>" → thay chữ (kênh nào cũng hiện); "disclaimer_duration": giây.
# Kênh khác (C/D) không hiện trừ khi job ghi rõ chữ. Ảnh <id>_thumb.png (chụp ở 0.15s) không có dòng này.
DISCLAIMER_CHANNELS = {"yt_hunghr6_deltaforce", "yt_truyen_1"}
DISCLAIMER_TEXT_VI = "Video người hâm mộ, không chính thức. Hình game © Proxima Beta và bên cấp phép."
DISCLAIMER_DURATION = 2.5
_DISCLAIMER_OFF = {"off", "false", "0", "no", "tắt", "tat"}


def disclaimer_cfg(job: dict[str, Any]) -> dict[str, Any] | None:
    """{"text", "duration"} của câu miễn trừ cho job, hoặc None (không hiện)."""
    flag = job.get("disclaimer")
    if isinstance(flag, str):
        if flag.strip().lower() in _DISCLAIMER_OFF:
            return None
        text = flag.strip() or None
    elif flag is None or flag is True:
        text = None
    else:  # False, 0, ...
        return None
    if text is None:
        if job.get("channel_id") not in DISCLAIMER_CHANNELS:
            return None
        text = DISCLAIMER_TEXT_VI
    try:
        dur = float(job.get("disclaimer_duration", DISCLAIMER_DURATION))
    except (TypeError, ValueError):
        dur = DISCLAIMER_DURATION
    return {"text": text, "duration": round(max(1.0, min(dur, 6.0)), 3)}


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
    fps = int(job.get("fps", 60))
    overlay_fps = int(job.get("overlay_fps", 30))
    voice = job.get("voice", "vi-VN-NamMinhNeural")
    rate = job.get("rate", "+25%")
    accent_color = job.get("accent_color", "#FFE600")
    bgm_volume = float(job.get("bgm_volume", 0.24))
    poster_dur = float(job.get("poster_duration", 0.45))

    shots_in = job.get("shots") or []
    if len(shots_in) < 12:
        raise ValueError(f"viral_poster_v9 requires >= 12 rapid cuts (got {len(shots_in)})")

    default_clip_rel = job.get("gameplay_clip") or ""
    default_clip_path = (PROJECT_ROOT / default_clip_rel) if default_clip_rel else None
    if default_clip_path and not default_clip_path.exists():
        raise FileNotFoundError(f"Default gameplay clip missing: {default_clip_path}")
    clip_dur_cache: dict[str, float] = {}
    if default_clip_path:
        clip_dur_cache[str(default_clip_path)] = max(8.0, probe_video_duration(default_clip_path, ffmpeg_exe))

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

            # Support per-shot distinct real source_clip (anti-reuse rule: max 1-2 cuts per source!)
            sh_clip_rel = sh.get("source_clip") or default_clip_rel
            sh_clip_path = PROJECT_ROOT / sh_clip_rel
            if not sh_clip_path.exists():
                raise FileNotFoundError(f"Shot {idx} source_clip missing: {sh_clip_path}")
            if str(sh_clip_path) not in clip_dur_cache:
                clip_dur_cache[str(sh_clip_path)] = max(4.0, probe_video_duration(sh_clip_path, ffmpeg_exe))
            sh_clip_dur = clip_dur_cache[str(sh_clip_path)]

            if "clip_offset" in sh:
                off = float(sh["clip_offset"]) % max(0.5, sh_clip_dur - seg_dur - 0.3)
            else:
                usable = max(0.5, sh_clip_dur - seg_dur - 1.0)
                off = round((idx * (usable / max(1, len(shots_in)))) % usable, 2)

            # Sharp framing mode: avoid destructive heavy zoom!
            # 'fit_sharp' keeps 100% of a wide 16:9 military/weapon frame razor-sharp over a tasteful blurred backdrop.
            # 'clean_fill' uses minimal <= 1.03x zoom so details stay crisp.
            framing = sh.get("framing") or job.get("framing") or "clean_fill"
            sh_crop_bot = float(sh.get("source_crop_bottom", crop_bot))
            sh_pre_crop = f"crop=iw:ih*{1.0 - sh_crop_bot:.3f}:0:0," if 0.01 <= sh_crop_bot <= 0.40 else ""
            c_out = tmp_dir / f"clip_{idx:02d}.mp4"
            if framing == "fit_sharp":
                vf_complex = (
                    f"[0:v]{sh_pre_crop}split=2[bg0][fg0];"
                    f"[bg0]scale=135:240:force_original_aspect_ratio=increase,crop=135:240,gblur=sigma=4,scale=1080:1920:flags=bilinear,eq=brightness=-0.12:saturation=1.18[bg];"
                    f"[fg0]scale=1080:-2:flags=lanczos,eq=contrast=1.14:saturation=1.24:brightness=0.04,unsharp=5:5:0.8:5:5:0.0[fg];"
                    f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={fps},format=yuv420p[v]"
                )
                subprocess.run(
                    [
                        ffmpeg_exe, "-y",
                        "-stream_loop", "-1", "-ss", f"{off:.2f}", "-i", str(sh_clip_path),
                        "-filter_complex", vf_complex, "-map", "[v]",
                        "-t", f"{seg_dur:.3f}", "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                        str(c_out),
                    ],
                    check=True,
                    capture_output=True,
                )
            else:
                cam_fx = sh.get("cam_fx", "drift")
                if cam_fx == "shake_hit":
                    sc_crop = (
                        f"{sh_pre_crop}scale=1112:1978:force_original_aspect_ratio=increase:flags=lanczos,"
                        "crop=1080:1920:"
                        "x='(iw-1080)/2 + if(lt(t,0.22), 14*sin(85*t)*(1-t/0.22), 0)':"
                        "y='(ih-1920)/2 + if(lt(t,0.22), 10*cos(80*t)*(1-t/0.22), 0)'"
                    )
                else:
                    sc_crop = (
                        f"{sh_pre_crop}scale=1104:1964:force_original_aspect_ratio=increase:flags=lanczos,"
                        "crop=1080:1920:"
                        "x='(iw-1080)/2 + 10*sin(2*PI*t/3.2)':"
                        "y='(ih-1920)/2 + 6*cos(2*PI*t/3.4)'"
                    )
                subprocess.run(
                    [
                        ffmpeg_exe, "-y",
                        "-stream_loop", "-1", "-ss", f"{off:.2f}", "-i", str(sh_clip_path),
                        "-vf", f"{sc_crop},eq=contrast=1.15:saturation=1.26:brightness=0.05:gamma=1.12,unsharp=5:5:0.7:5:5:0.0,setsar=1,fps={fps},format=yuv420p",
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
                    "chunks": _build_chunks_for_scene(speech.words, seg_dur, narration),
                }
            )
            cursor_t += seg_dur

        gameplay_duration = cursor_t
        total_duration = poster_dur + gameplay_duration
        total_overlay_frames = max(overlay_fps, int(math.ceil(total_duration * overlay_fps)))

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
            "disclaimer": disclaimer_cfg(job),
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

            # Save high-CTR 9:16 viral poster thumbnail from t=0.15s! (không có dòng miễn trừ)
            page.evaluate("t => window.renderAtTime(t, {thumb: true})", 0.15)
            page.screenshot(path=str(thumb_path), type="png", omit_background=False)

            cmd = [
                ffmpeg_exe, "-y",
                "-i", str(base_video),
                "-f", "image2pipe", "-vcodec", "png", "-r", str(overlay_fps), "-i", "-",
                "-i", str(master_audio),
                "-filter_complex", f"[0:v][1:v]overlay=0:0:shortest=1,fps={fps},format=yuv420p[vout]",
                "-map", "[vout]", "-map", "2:a",
                "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-r", str(fps),
                "-c:a", "copy", "-shortest", "-movflags", "+faststart",
                str(final_video_path),
            ]
            with ff_err_log.open("wb") as err_fp:
                ff_proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_fp)
                assert ff_proc.stdin is not None
                try:
                    for frame_idx in range(total_overlay_frames):
                        t = frame_idx / overlay_fps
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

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
from app.media_fetcher_v4 import MediaPoolV4
from app.motion_renderer import _build_chunks_for_scene, _find_browser_exe
from app.qa import run_qa_check

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "output"
OVERLAY_V4_PATH = Path(__file__).resolve().parent / "overlay_v4.html"


def _build_shot_clip(
    ffmpeg_exe: str,
    pool: MediaPoolV4,
    shot: dict[str, Any],
    seg_dur: float,
    out_clip: Path,
    fps: int = 30,
) -> None:
    """Slice and dynamically grade a real 1080x1920 moving HD video clip for one shot."""
    split_media = shot.get("split_media")
    cam_fx = shot.get("cam_fx", "drift")

    if split_media and isinstance(split_media, list) and len(split_media) == 2:
        p_top, off_top = pool.next_clip(split_media[0], seg_dur + 0.4)
        p_bot, off_bot = pool.next_clip(split_media[1], seg_dur + 0.4)
        top_pre = "crop=iw:ih*0.76:0:ih*0.12," if "steam_" in p_top.name else ""
        bot_pre = "crop=iw:ih*0.76:0:ih*0.12," if "steam_" in p_bot.name else ""
        cmd = [
            ffmpeg_exe,
            "-y",
            "-stream_loop", "-1", "-ss", f"{off_top:.2f}", "-i", str(p_top),
            "-stream_loop", "-1", "-ss", f"{off_bot:.2f}", "-i", str(p_bot),
            "-filter_complex",
            (
                f"[0:v]{top_pre}scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960,"
                "eq=contrast=1.10:saturation=1.20:brightness=0.04,setsar=1[top];"
                f"[1:v]{bot_pre}scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960,"
                "eq=contrast=1.08:saturation=1.18:brightness=0.02,setsar=1[bot];"
                f"[top][bot]vstack=inputs=2,fps={fps},format=yuv420p[v]"
            ),
            "-map", "[v]",
            "-t", f"{seg_dur:.3f}",
            "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            str(out_clip),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        return

    src = shot.get("media") or "office"
    src_path, offset = pool.next_clip(src, seg_dur + 0.5)

    # Strip baked-in cinema letterbox bars from Steam game trailers (21:9 inside 16:9)
    pre_crop = "crop=iw:ih*0.76:0:ih*0.12," if "steam_" in src_path.name else ""
    grade = (
        "eq=contrast=1.10:saturation=1.22:brightness=0.05"
        if "steam_" in src_path.name
        else "eq=contrast=1.08:saturation=1.18:brightness=0.02"
    )

    # Speed modifier
    pts_filter = ""
    if cam_fx == "speed_ramp":
        pts_filter = "setpts=0.78*PTS,"
    elif cam_fx == "slow_mo":
        pts_filter = "setpts=1.32*PTS,"

    # Dynamic 30fps camera motion (zero slow zoompan, 100% smooth real motion)
    if cam_fx == "shake_hit":
        scale_crop = (
            "scale=1160:2062:force_original_aspect_ratio=increase,"
            "crop=1080:1920:"
            "x='(iw-1080)/2 + if(lt(t,0.28), 28*sin(95*t)*(1-t/0.28), 0)':"
            "y='(ih-1920)/2 + if(lt(t,0.28), 22*cos(88*t)*(1-t/0.28), 0)'"
        )
    elif cam_fx == "drift":
        scale_crop = (
            "scale=1150:2044:force_original_aspect_ratio=increase,"
            "crop=1080:1920:"
            "x='(iw-1080)/2 + 24*sin(2*PI*t/2.8)':"
            "y='(ih-1920)/2 + 14*cos(2*PI*t/3.2)'"
        )
    else:
        # Subtle punch-in framing
        scale_crop = (
            "scale=1180:2098:force_original_aspect_ratio=increase,"
            "crop=1080:1920:"
            "x='(iw-1080)/2 + 18*cos(PI*t/2.2)':"
            "y='(ih-1920)/2'"
        )

    vf = (
        f"{pts_filter}{pre_crop}{scale_crop},"
        f"{grade},"
        f"setsar=1,fps={fps},format=yuv420p"
    )
    cmd = [
        ffmpeg_exe,
        "-y",
        "-stream_loop", "-1",
        "-ss", f"{offset:.2f}",
        "-i", str(src_path),
        "-vf", vf,
        "-t", f"{seg_dur:.3f}",
        "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
        str(out_clip),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def render_cinema_v4(job: dict[str, Any]) -> dict[str, Any]:
    """
    Engine V4 (cinema_v4) — True Multi-Cut Real-Footage Viral Shorts Engine:
    - 14–22 rapid real-video cuts per 40s Short (~1.8–2.6s per shot, ZERO PowerPoint slides!)
    - 100% full-bleed moving HD video footage (Steam Delta Force gameplay + Mixkit 1080p stock clips)
    - Split-screen 2-video VS cuts, handheld impact shake, white flash transitions, speed-ramps
    - Animated deadpan Tríck lỏr Mascot puppet + rubber stamps + transparent kinetic HUD + Hormozi captions
    - Enforces strict visual & motion QA V2 with 16-frame contact sheet verification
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
    rate = job.get("rate", "+14%")
    accent_color = job.get("accent_color", "#FFE600")
    bgm_volume = float(job.get("bgm_volume", 0.22))
    persona = job.get("persona", "delta_force")
    watermark = job.get("watermark", "TRÍCK LỎR")
    shots_in = job.get("shots") or []
    if len(shots_in) < 8:
        raise ValueError(f"cinema_v4 requires at least 8 rapid cuts (got {len(shots_in)})")

    upsert_video(
        {
            "id": video_id,
            "channel_id": job.get("channel_id", ""),
            "title": job.get("title", video_id),
            "description": job.get("description", ""),
            "hashtags": job.get("hashtags", []),
            "niche": job.get("niche", "cinema_v4"),
            "format": fmt,
            "language": job.get("language", "vi"),
            "voice": voice,
            "script_json": job,
            "status": "rendering",
        }
    )
    log_activity(video_id, "render_v4_start", f"Cinema V4 ({len(shots_in)} real-video cuts, {width}x{height}@{fps}fps)")

    # Collect all media topics and preload real HD footage pool
    topics_needed: list[str] = []
    for sh in shots_in:
        if sh.get("media"):
            topics_needed.append(str(sh["media"]))
        if isinstance(sh.get("split_media"), list):
            topics_needed.extend(str(x) for x in sh["split_media"])
    pool = MediaPoolV4()
    pool.preload_topics(topics_needed, per_topic=2)

    final_video_path = OUTPUT_DIR / f"{video_id}.mp4"
    thumb_path = OUTPUT_DIR / f"{video_id}_thumb.png"

    with tempfile.TemporaryDirectory(prefix=f"cinema_v4_{video_id}_") as tmp:
        tmp_dir = Path(tmp)
        voice_segments: list[Path] = []
        shot_clips: list[Path] = []
        timeline_shots: list[dict[str, Any]] = []
        sfx_events: list[tuple[float, str, float]] = []
        cursor_t = 0.0

        for idx, sh in enumerate(shots_in):
            narration = sh["narration"].strip()
            pause_after = float(sh.get("pause_after", 0.06))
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
                    "-t", f"{seg_dur:.3f}",
                    str(seg_wav),
                ],
                check=True,
                capture_output=True,
            )
            voice_segments.append(seg_wav)

            # Build real moving HD video clip for this cut
            clip_path = tmp_dir / f"clip_{idx:02d}.mp4"
            _build_shot_clip(ffmpeg_exe, pool, sh, seg_dur, clip_path, fps=fps)
            shot_clips.append(clip_path)

            # Sync punchy Foley SFX to cut rhythm
            ov = sh.get("overlay", "clean")
            if idx == 0:
                sfx_events.append((0.02, "boom", 0.78))
            elif sh.get("sfx"):
                sfx_events.append((max(0.0, cursor_t - 0.02), sh["sfx"], 0.68))
            elif ov == "stamp_verdict":
                sfx_events.append((cursor_t + 0.04, "boom", 0.72))
            elif ov == "notif_toast":
                sfx_events.append((cursor_t + 0.06, "ping", 0.68))
            elif ov == "mascot_react":
                sfx_events.append((cursor_t + 0.05, "pop", 0.62))
            elif ov == "split_labels":
                sfx_events.append((cursor_t + 0.03, "whoosh", 0.66))
            elif idx % 2 == 1:
                sfx_events.append((max(0.0, cursor_t - 0.03), "shutter", 0.42))
            else:
                sfx_events.append((max(0.0, cursor_t - 0.03), "whoosh", 0.45))

            timeline_shots.append(
                {
                    "start": round(cursor_t, 4),
                    "end": round(cursor_t + seg_dur, 4),
                    "overlay": ov,
                    "data": sh.get("data") or {},
                    "flash": bool(sh.get("flash", idx > 0 and idx % 3 == 0)),
                    "mascot_corner": sh.get("mascot_corner"),
                    "chunks": _build_chunks_for_scene(speech.words, seg_dur),
                }
            )
            cursor_t += seg_dur

        total_duration = cursor_t
        total_frames = max(fps, int(math.ceil(total_duration * fps)))

        # Concatenate real HD moving video cuts into base_video.mp4
        vconcat = tmp_dir / "video_concat.txt"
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

        # Master Audio (Studio Voice EQ + Foley SFX + 112 BPM beat)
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

        # Composite transparent RGBA motion-graphics + animated mascot + captions ON TOP of base_video.mp4
        ff_log_path = tmp_dir / "ffmpeg_v4.log"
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
                "-c:a", "copy",
                "-shortest",
                "-movflags", "+faststart",
                str(final_video_path),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=ff_log_fh,
        )

        payload = {
            "total_duration": total_duration,
            "accent_color": accent_color,
            "persona": persona,
            "watermark": watermark,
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
            page.goto(OVERLAY_V4_PATH.resolve().as_uri(), wait_until="load")
            page.evaluate("payload => window.initTimelineV4(payload)", payload)

            assert ff_proc.stdin is not None
            for frame_idx in range(total_frames):
                t = frame_idx / fps
                page.evaluate("t => window.renderFrameV4(t)", t)
                png_bytes = page.screenshot(type="png", omit_background=True)
                ff_proc.stdin.write(png_bytes)
            ff_proc.stdin.close()
            browser.close()

        ret = ff_proc.wait()
        ff_log_fh.close()
        if ret != 0:
            err_tail = ff_log_path.read_text(encoding="utf-8", errors="ignore")[-1200:]
            raise RuntimeError(f"FFmpeg V4 composite failed (code {ret}): {err_tail}")

    # Extract crisp composite thumbnail from real rendered video at 0.55s
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-ss", "0.55", "-i", str(final_video_path),
            "-vframes", "1", str(thumb_path),
        ],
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
            "niche": job.get("niche", "cinema_v4"),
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
    log_activity(video_id, "render_v4_complete", f"Cinema V4 rendered {total_duration:.1f}s ({len(shots_in)} cuts)")
    run_qa_check(video_id)
    return get_video(video_id) or {}

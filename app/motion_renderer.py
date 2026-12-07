from __future__ import annotations

import base64
import json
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
    extract_voice_envelope,
    synthesize_speech,
)
from app.db import get_video, log_activity, upsert_video
from app.qa import run_qa_check

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "output"
TEMPLATE_PATH = Path(__file__).resolve().parent / "motion_template.html"

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def _find_browser_exe() -> str | None:
    for p in CHROME_CANDIDATES:
        if Path(p).exists():
            return p
    return None  # On Linux Cloud (Colab / GitHub Actions), use Playwright's bundled Chromium


def _img_to_data_uri(path_str: str | None) -> str:
    if not path_str:
        return ""
    p = Path(path_str)
    if not p.exists():
        return ""
    ext = p.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in {"jpg", "jpeg"} else "image/png"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _build_chunks_for_scene(words: list[WordTiming], seg_dur: float) -> list[dict[str, Any]]:
    """Group spoken words into 3-4 word punchy viral subtitle chunks with zero overlap."""
    raw_chunks: list[list[WordTiming]] = []
    cur: list[WordTiming] = []
    cur_len = 0
    for w in words:
        wlen = len(w.text) + (1 if cur else 0)
        if cur and (len(cur) >= 4 or cur_len + wlen > 22):
            raw_chunks.append(cur)
            cur = [w]
            cur_len = len(w.text)
        else:
            cur.append(w)
            cur_len += wlen
    if cur:
        raw_chunks.append(cur)

    out: list[dict[str, Any]] = []
    for ci, ch in enumerate(raw_chunks):
        next_ch_start = raw_chunks[ci + 1][0].start if ci + 1 < len(raw_chunks) else seg_dur
        ch_start = max(0.0, ch[0].start)
        ch_end = min(seg_dur, max(ch[-1].end + 0.12, next_ch_start - 0.005))
        if ci + 1 < len(raw_chunks):
            ch_end = min(ch_end, max(ch_start + 0.05, next_ch_start - 0.005))

        w_list = []
        for wi, wt in enumerate(ch):
            ws = max(0.0, wt.start)
            we = ch[wi + 1].start - 0.004 if wi + 1 < len(ch) else ch_end
            we = max(ws + 0.03, we)
            w_list.append({"text": wt.text, "start": round(ws, 4), "end": round(we, 4)})
        out.append({"start": round(ch_start, 4), "end": round(ch_end, 4), "words": w_list})
    return out


def render_motion_video_v2(job: dict[str, Any]) -> dict[str, Any]:
    """
    Broadcast-grade Motion Graphics V2 renderer:
    - Real 30fps HTML5/CSS3/Canvas animated motion graphics via headless Chrome CDP -> FFmpeg pipe
    - Voice-reactive 24-bar audio visualizer synced to exact RMS envelope
    - Elastic spring-bounce Hormozi/TikTok kinetic captions
    - Synced cinematic SFX (boom, whoosh, pop, ding) + modern 112 BPM beat + Studio Voice EQ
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
    rate = job.get("rate", "+10%")
    accent_color = job.get("accent_color", "#FFD93D")
    bgm_volume = float(job.get("bgm_volume", 0.22))
    scenes_in = job.get("scenes", [])
    if not scenes_in:
        raise ValueError("Job must contain at least one scene")

    upsert_video(
        {
            "id": video_id,
            "channel_id": job.get("channel_id", ""),
            "title": job.get("title", video_id),
            "description": job.get("description", ""),
            "hashtags": job.get("hashtags", []),
            "niche": job.get("niche", "general"),
            "format": fmt,
            "language": job.get("language", "vi"),
            "voice": voice,
            "script_json": job,
            "status": "rendering",
        }
    )
    log_activity(video_id, "render_v2_start", f"Motion Graphics V2 ({len(scenes_in)} scenes, {width}x{height}@{fps}fps)")

    final_video_path = OUTPUT_DIR / f"{video_id}.mp4"
    thumb_path = OUTPUT_DIR / f"{video_id}_thumb.png"

    with tempfile.TemporaryDirectory(prefix=f"motion_v2_{video_id}_") as tmp:
        tmp_dir = Path(tmp)
        timeline_scenes: list[dict[str, Any]] = []
        voice_segments: list[Path] = []
        sfx_events: list[tuple[float, str, float]] = []
        cursor_t = 0.0

        # 1. Synthesize each scene's speech + build exact word/SFX timeline
        for idx, sc in enumerate(scenes_in):
            narration = sc["narration"].strip()
            pause_after = float(sc.get("pause_after", 0.28))
            speech = synthesize_speech(
                text=narration,
                out_path_stem=tmp_dir / f"v_{idx:02d}",
                ffmpeg_exe=ffmpeg_exe,
                voice=voice,
                rate=rate,
            )
            seg_dur = speech.duration + pause_after
            # Normalize & pad each scene voice WAV for clean concat
            seg_wav = tmp_dir / f"v_{idx:02d}_pad.wav"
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

            # Schedule punchy SFX automatically
            if idx == 0:
                sfx_events.append((0.02, "boom", 0.72))
            else:
                sfx_events.append((max(0.0, cursor_t - 0.06), "whoosh", 0.65))
                if sc.get("sfx"):
                    sfx_events.append((cursor_t + 0.05, sc["sfx"], 0.65))

            vt = sc.get("visual_type", "hero_hook")
            vd = sc.get("visual_data") or {}
            if vt == "leak_cards":
                items = vd.get("items") or []
                per_it = (seg_dur * 0.72) / max(len(items), 1)
                for ii in range(len(items)):
                    sfx_events.append((cursor_t + ii * per_it + 0.04, "pop", 0.55))
            elif vt == "before_after":
                sfx_events.append((cursor_t + min(1.4, seg_dur * 0.36) + 0.05, "ding", 0.60))
            elif vt == "counter_shock":
                sfx_events.append((cursor_t + 0.15, "boom", 0.50))

            timeline_scenes.append(
                {
                    "start": round(cursor_t, 4),
                    "end": round(cursor_t + seg_dur, 4),
                    "headline": sc.get("headline", ""),
                    "visual_type": vt,
                    "visual_data": vd,
                    "image_data_uri": _img_to_data_uri(sc.get("image_path")),
                    "photo_opacity": sc.get("photo_opacity", 0.34),
                    "chunks": _build_chunks_for_scene(speech.words, seg_dur),
                }
            )
            cursor_t += seg_dur

        total_duration = cursor_t
        total_frames = max(fps, int(math.ceil(total_duration * fps)))

        # 2. Concatenate master voice track + extract real-time RMS envelope
        concat_txt = tmp_dir / "voice_concat.txt"
        concat_txt.write_text("\n".join(f"file '{p.as_posix()}'" for p in voice_segments), encoding="utf-8")
        voice_master = tmp_dir / "voice_master.wav"
        subprocess.run(
            [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(voice_master)],
            check=True,
            capture_output=True,
        )
        voice_envelope = extract_voice_envelope(ffmpeg_exe, voice_master, total_duration, fps=fps)

        # 3. Build synced SFX track + Master Audio Mix (Studio Voice EQ + SFX + Modern 112 BPM Beat)
        sfx_wav = build_sfx_track(sfx_events, total_duration, tmp_dir / "sfx_track.wav")
        bgm_path = Path(job["bgm_path"]) if job.get("bgm_path") and Path(job["bgm_path"]).exists() else audio_assets["bgm"]
        master_audio = tmp_dir / "master_audio.aac"
        fade_out_st = max(0.0, total_duration - 1.0)
        audio_cmd = [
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
                "[0:a]highpass=f=85,equalizer=f=240:t=q:w=1:g=2.2,equalizer=f=3600:t=q:w=1.2:g=3.5,"
                "acompressor=threshold=-18dB:ratio=3:attack=5:release=60,volume=1.18,"
                "aformat=sample_rates=44100:channel_layouts=stereo[vox];"
                "[1:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=0.85[sfx];"
                f"[2:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={bgm_volume:.3f},"
                f"afade=t=in:st=0:d=0.5,afade=t=out:st={fade_out_st:.3f}:d=1.0[bgm];"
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
        ]
        subprocess.run(audio_cmd, check=True, capture_output=True)

        # 4. Render 30fps deterministic frames via headless Chrome CDP piped straight to FFmpeg!
        timeline_payload = {
            "width": width,
            "height": height,
            "fps": fps,
            "accent_color": accent_color,
            "channel_name": job.get("channel_name", "TramAITC"),
            "niche_label": job.get("niche_label", "STUDIO"),
            "footer_hint": job.get("footer_hint", "Lưu lại ngay & Follow để xem phần tiếp theo"),
            "scenes": timeline_scenes,
            "voice_envelope": voice_envelope,
        }

        ff_pipe_cmd = [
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
        ]

        ff_proc = subprocess.Popen(
            ff_pipe_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        assert ff_proc.stdin is not None

        thumb_frame_idx = min(total_frames - 1, int(fps * 0.85))
        with sync_playwright() as p:
            launch_kwargs: dict[str, Any] = {
                "headless": True,
                "args": [
                    "--no-sandbox",
                    "--disable-gpu-sandbox",
                    "--hide-scrollbars",
                    "--mute-audio",
                ],
            }
            if browser_exe:
                launch_kwargs["executable_path"] = browser_exe
            browser = p.chromium.launch(**launch_kwargs)
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.goto(TEMPLATE_PATH.as_uri(), wait_until="load")
            page.evaluate("(d) => window.initTimeline(d)", timeline_payload)
            cdp = page.context.new_cdp_session(page)

            for f_idx in range(total_frames):
                t_sec = f_idx / fps
                page.evaluate("([t, fi]) => window.renderAt(t, fi)", [t_sec, f_idx])
                shot = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 93})
                jpg_bytes = base64.b64decode(shot["data"])
                ff_proc.stdin.write(jpg_bytes)

                if f_idx == thumb_frame_idx:
                    png_shot = cdp.send("Page.captureScreenshot", {"format": "png"})
                    thumb_path.write_bytes(base64.b64decode(png_shot["data"]))

            browser.close()

        ff_proc.stdin.close()
        stderr_out = ff_proc.stderr.read().decode("utf-8", errors="ignore") if ff_proc.stderr else ""
        ret = ff_proc.wait()
        if ret != 0:
            log_activity(video_id, "render_v2_error", stderr_out[-800:])
            raise RuntimeError(f"FFmpeg V2 pipe failed:\n{stderr_out[-1000:]}")

    rec = upsert_video(
        {
            "id": video_id,
            "channel_id": job.get("channel_id", ""),
            "title": job.get("title", video_id),
            "description": job.get("description", ""),
            "hashtags": job.get("hashtags", []),
            "niche": job.get("niche", "general"),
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
    log_activity(video_id, "render_v2_complete", f"Rendered Motion V2 {total_duration:.1f}s -> {final_video_path.name}")
    run_qa_check(video_id)
    return get_video(video_id) or rec

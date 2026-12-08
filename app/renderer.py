from __future__ import annotations

import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from app.audio import WordTiming, ensure_default_audio_assets, synthesize_speech
from app.db import log_activity, upsert_video

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "output"

FONT_BOLD_CANDIDATES = [
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\tahomabd.ttf",
    r"C:\Windows\Fonts\calibrib.ttf",
]
FONT_REG_CANDIDATES = [
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\tahoma.ttf",
]


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = FONT_BOLD_CANDIDATES if bold else FONT_REG_CANDIDATES
    for fp in candidates:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size=size)
    return ImageFont.load_default()  # type: ignore[return-value]


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur: list[str] = []
    for w in words:
        trial = " ".join(cur + [w])
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= max_width or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines


def _fit_cover(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    src_w, src_h = img.size
    scale = max(target_w / src_w, target_h / src_h)
    new_w = int(math.ceil(src_w * scale))
    new_h = int(math.ceil(src_h * scale))
    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def _make_procedural_bg(width: int, height: int, idx: int, accent_rgb: tuple[int, int, int]) -> Image.Image:
    """Sleek dark studio gradient fallback when no scene image is supplied."""
    img = Image.new("RGB", (width, height), (14, 17, 28))
    draw = ImageDraw.Draw(img)
    r2, g2, b2 = accent_rgb
    for y in range(height):
        ratio = y / max(height - 1, 1)
        r = int(12 + (r2 * 0.16) * (1 - abs(ratio - 0.35)))
        g = int(16 + (g2 * 0.16) * (1 - abs(ratio - 0.35)))
        b = int(28 + (b2 * 0.22) * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Glowing bokeh circles
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    cx = int(width * (0.25 + 0.5 * ((idx * 37) % 10) / 10.0))
    cy = int(height * (0.25 + 0.35 * ((idx * 53) % 10) / 10.0))
    rad = int(min(width, height) * 0.42)
    gdraw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(r2, g2, b2, 75))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=90))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    return img


def _render_static_chrome(
    width: int,
    height: int,
    headline: str,
    channel_name: str,
    scene_idx: int,
    total_scenes: int,
    accent_hex: str = "#FFD93D",
) -> Image.Image:
    """Render top/bottom cinematic readability gradient, top headline pill, watermark, and progress bar."""
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Top readability gradient
    top_grad_h = int(height * 0.24)
    for y in range(top_grad_h):
        alpha = int(175 * (1.0 - y / top_grad_h) ** 1.4)
        draw.line([(0, y), (width, y)], fill=(6, 9, 16, alpha))

    # Bottom readability gradient (behind captions)
    bot_grad_h = int(height * 0.40)
    start_y = height - bot_grad_h
    for i in range(bot_grad_h):
        alpha = int(220 * (i / bot_grad_h) ** 1.35)
        draw.line([(0, start_y + i), (width, start_y + i)], fill=(6, 9, 16, alpha))

    # Parse accent color
    ah = accent_hex.lstrip("#")
    accent_rgb = tuple(int(ah[i : i + 2], 16) for i in (0, 2, 4)) if len(ah) == 6 else (255, 217, 61)

    # Top headline badge
    if headline.strip():
        font_h = _load_font(44 if width <= 1080 else 48, bold=True)
        txt = headline.strip().upper()
        lines = _wrap_text(draw, txt, font_h, int(width * 0.80))
        line_h = 56
        block_h = len(lines) * line_h
        max_lw = max((draw.textbbox((0, 0), ln, font=font_h)[2] for ln in lines), default=200)
        pad_x, pad_y = 38, 22
        pill_w = min(int(width * 0.88), max_lw + pad_x * 2)
        pill_h = block_h + pad_y * 2
        px0 = (width - pill_w) // 2
        py0 = int(height * 0.085) if height > width else int(height * 0.06)

        draw.rounded_rectangle(
            [px0, py0, px0 + pill_w, py0 + pill_h],
            radius=24,
            fill=(15, 20, 34, 215),
            outline=(*accent_rgb, 240),
            width=4,
        )
        cy = py0 + pad_y
        for ln in lines:
            bbox = draw.textbbox((0, 0), ln, font=font_h)
            lw = bbox[2] - bbox[0]
            draw.text(((width - lw) // 2, cy), ln, font=font_h, fill=(*accent_rgb, 255))
            cy += line_h

    # Subtle channel watermark
    if channel_name.strip():
        font_wm = _load_font(30, bold=True)
        wm_txt = f"@{channel_name.strip().lstrip('@')}"
        bbox = draw.textbbox((0, 0), wm_txt, font=font_wm)
        wm_w = bbox[2] - bbox[0]
        wx = (width - wm_w) // 2
        wy = height - 88
        draw.text((wx + 2, wy + 2), wm_txt, font=font_wm, fill=(0, 0, 0, 170))
        draw.text((wx, wy), wm_txt, font=font_wm, fill=(255, 255, 255, 185))

    # Top thin progress bar across scenes
    bar_margin = 48
    bar_w = width - bar_margin * 2
    bar_y = 34
    draw.rounded_rectangle([bar_margin, bar_y, bar_margin + bar_w, bar_y + 10], radius=5, fill=(255, 255, 255, 65))
    fill_w = max(20, int(bar_w * ((scene_idx + 1) / max(total_scenes, 1))))
    draw.rounded_rectangle([bar_margin, bar_y, bar_margin + fill_w, bar_y + 10], radius=5, fill=(*accent_rgb, 245))

    return overlay


def _chunk_words(words: list[WordTiming], max_words: int = 4, max_chars: int = 24) -> list[list[WordTiming]]:
    chunks: list[list[WordTiming]] = []
    cur: list[WordTiming] = []
    cur_len = 0
    for w in words:
        wlen = len(w.text) + (1 if cur else 0)
        if cur and (len(cur) >= max_words or cur_len + wlen > max_chars):
            chunks.append(cur)
            cur = [w]
            cur_len = len(w.text)
        else:
            cur.append(w)
            cur_len += wlen
    if cur:
        chunks.append(cur)
    return chunks


def _render_karaoke_png(
    chunk: list[WordTiming],
    active_idx: int,
    box_w: int,
    box_h: int,
    accent_rgb: tuple[int, int, int],
) -> Image.Image:
    """Render a transparent PNG caption chunk with the currently spoken word highlighted."""
    img = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = _load_font(62 if box_w <= 1040 else 66, bold=True)

    # Measure each word width + space
    space_w = int(draw.textbbox((0, 0), " ", font=font)[2])
    word_boxes = []
    total_w = 0
    for i, wt in enumerate(chunk):
        txt = wt.text.upper()
        bb = draw.textbbox((0, 0), txt, font=font)
        ww = bb[2] - bb[0]
        wh = bb[3] - bb[1]
        word_boxes.append((txt, ww, wh))
        total_w += ww + (space_w if i > 0 else 0)

    # If wider than box, shrink font gracefully
    if total_w > box_w - 60:
        scale = (box_w - 60) / max(total_w, 1)
        font = _load_font(max(34, int(62 * scale)), bold=True)
        space_w = int(draw.textbbox((0, 0), " ", font=font)[2])
        word_boxes = []
        total_w = 0
        for i, wt in enumerate(chunk):
            txt = wt.text.upper()
            bb = draw.textbbox((0, 0), txt, font=font)
            ww = bb[2] - bb[0]
            wh = bb[3] - bb[1]
            word_boxes.append((txt, ww, wh))
            total_w += ww + (space_w if i > 0 else 0)

    # Subtle dark pill behind chunk
    pill_pad_x, pill_pad_y = 34, 24
    max_h = max((wh for _, _, wh in word_boxes), default=60)
    pill_w = min(box_w - 20, total_w + pill_pad_x * 2)
    pill_h = max_h + pill_pad_y * 2 + 12
    px0 = (box_w - pill_w) // 2
    py0 = (box_h - pill_h) // 2
    draw.rounded_rectangle(
        [px0, py0, px0 + pill_w, py0 + pill_h],
        radius=26,
        fill=(10, 14, 24, 185),
    )

    x_cur = (box_w - total_w) // 2
    y_text = (box_h - max_h) // 2 - 6

    for i, (txt, ww, _wh) in enumerate(word_boxes):
        is_active = i == active_idx
        fill_color = (*accent_rgb, 255) if is_active else (255, 255, 255, 255)
        # Drop shadow + crisp black stroke for high contrast
        draw.text(
            (x_cur + 3, y_text + 4),
            txt,
            font=font,
            fill=(0, 0, 0, 210),
        )
        draw.text(
            (x_cur, y_text),
            txt,
            font=font,
            fill=fill_color,
            stroke_width=5,
            stroke_fill=(8, 10, 16, 255),
        )
        x_cur += ww + space_w

    return img


def _render_thumbnail(
    bg_image_path: Path | None,
    title: str,
    niche_label: str,
    out_path: Path,
    width: int,
    height: int,
    accent_hex: str = "#FFD93D",
) -> None:
    ah = accent_hex.lstrip("#")
    accent_rgb = tuple(int(ah[i : i + 2], 16) for i in (0, 2, 4)) if len(ah) == 6 else (255, 217, 61)

    if bg_image_path and bg_image_path.exists():
        base = _fit_cover(Image.open(bg_image_path).convert("RGB"), width, height)
    else:
        base = _make_procedural_bg(width, height, 0, accent_rgb)

    rgba = base.convert("RGBA")
    shade = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shade)
    for y in range(height):
        alpha = int(45 + 175 * (y / height) ** 1.2)
        sdraw.line([(0, y), (width, y)], fill=(8, 10, 18, alpha))
    rgba = Image.alpha_composite(rgba, shade)
    draw = ImageDraw.Draw(rgba)

    # Top badge
    font_tag = _load_font(44, bold=True)
    tag = niche_label.upper()
    tb = draw.textbbox((0, 0), tag, font=font_tag)
    tw = tb[2] - tb[0]
    tx = (width - tw - 60) // 2
    ty = int(height * 0.14)
    draw.rounded_rectangle([tx, ty, tx + tw + 60, ty + 78], radius=20, fill=(*accent_rgb, 255))
    draw.text((tx + 30, ty + 14), tag, font=font_tag, fill=(12, 14, 22, 255))

    # Big center-lower title
    font_title = _load_font(84 if width <= 1080 else 92, bold=True)
    lines = _wrap_text(draw, title.upper(), font_title, int(width * 0.86))[:4]
    line_h = 104
    start_y = int(height * 0.56) - (len(lines) * line_h) // 2
    for ln in lines:
        bb = draw.textbbox((0, 0), ln, font=font_title)
        lw = bb[2] - bb[0]
        draw.text(
            ((width - lw) // 2, start_y),
            ln,
            font=font_title,
            fill=(255, 255, 255, 255),
            stroke_width=8,
            stroke_fill=(8, 10, 16, 255),
        )
        start_y += line_h

    out_path.parent.mkdir(parents=True, exist_ok=True)
    rgba.convert("RGB").save(out_path, "PNG")


def _zoompan_expr(motion: str, frames: int, width: int, height: int) -> str:
    """Smooth 30fps Ken Burns motion expression for FFmpeg zoompan."""
    fmax = max(frames, 1)
    if motion == "zoom_out":
        z = f"max(1.0,1.14-0.14*on/{fmax})"
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"
    elif motion == "pan_left":
        z = "1.12"
        x = f"(iw-iw/zoom)*(1-on/{fmax})"
        y = "ih/2-(ih/zoom/2)"
    elif motion == "pan_right":
        z = "1.12"
        x = f"(iw-iw/zoom)*(on/{fmax})"
        y = "ih/2-(ih/zoom/2)"
    else:  # zoom_in default
        z = f"min(1.14,1.0+0.14*on/{fmax})"
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"
    return f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={width}x{height}:fps=30"


def render_video_job(job: dict[str, Any]) -> dict[str, Any]:
    """
    Render a complete studio video from a structured job dict and register it in SQLite.

    Expected job keys:
      - id: str (e.g. 'vid_20261207_001')
      - title: str
      - description: str
      - hashtags: list[str]
      - niche: str
      - format: 'vertical_9x16' | 'horizontal_16x9'
      - language: 'vi' | 'en'
      - voice: str (default 'vi-VN-NamMinhNeural')
      - rate: str (default '+6%')
      - channel_name: str
      - accent_color: str (default '#FFD93D')
      - bgm_volume: float (default 0.14)
      - scenes: list[{
            narration: str,
            headline?: str,
            image_path?: str,
            motion?: 'zoom_in'|'zoom_out'|'pan_left'|'pan_right',
            pause_after?: float
        }]
    """
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    audio_assets = ensure_default_audio_assets()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    video_id = job["id"]
    fmt = job.get("format", "vertical_9x16")
    width, height = (1080, 1920) if fmt == "vertical_9x16" else (1920, 1080)
    voice = job.get("voice", "vi-VN-NamMinhNeural")
    rate = job.get("rate", "+6%")
    channel_name = job.get("channel_name", "KienThucNhanh")
    accent_hex = job.get("accent_color", "#FFD93D")
    ah = accent_hex.lstrip("#")
    accent_rgb = tuple(int(ah[i : i + 2], 16) for i in (0, 2, 4)) if len(ah) == 6 else (255, 217, 61)
    bgm_volume = float(job.get("bgm_volume", 0.14))
    scenes = job.get("scenes", [])
    if not scenes:
        raise ValueError("Job must contain at least one scene")

    upsert_video(
        {
            "id": video_id,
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
    log_activity(video_id, "render_start", f"Rendering {len(scenes)} scenes ({width}x{height})")

    final_video_path = OUTPUT_DIR / f"{video_id}.mp4"
    thumb_path = OUTPUT_DIR / f"{video_id}_thumb.png"
    first_bg_path: Path | None = None
    total_duration = 0.0

    with tempfile.TemporaryDirectory(prefix=f"studio_{video_id}_") as tmp:
        tmp_dir = Path(tmp)
        segment_paths: list[Path] = []

        for idx, scene in enumerate(scenes):
            narration = scene["narration"].strip()
            headline = scene.get("headline", "")
            motion = scene.get("motion", ["zoom_in", "pan_right", "zoom_out", "pan_left"][idx % 4])
            pause_after = float(scene.get("pause_after", 0.35))

            # 1. Synthesize speech + word timings
            speech = synthesize_speech(
                text=narration,
                out_path_stem=tmp_dir / f"scene_{idx:02d}_voice",
                ffmpeg_exe=ffmpeg_exe,
                voice=voice,
                rate=rate,
            )
            seg_dur = speech.duration + pause_after
            total_duration += seg_dur
            frames = max(30, int(math.ceil(seg_dur * 30)))

            # 2. Prepare scene background image (overscaled slightly for crisp zoompan)
            img_path_str = scene.get("image_path")
            bg_file = tmp_dir / f"scene_{idx:02d}_bg.png"
            if img_path_str and Path(img_path_str).exists():
                src_p = Path(img_path_str)
                if first_bg_path is None:
                    first_bg_path = src_p
                bg_img = _fit_cover(Image.open(src_p).convert("RGB"), int(width * 1.16), int(height * 1.16))
            else:
                bg_img = _make_procedural_bg(int(width * 1.16), int(height * 1.16), idx, accent_rgb)
            bg_img.save(bg_file, "PNG")

            # 3. Render static chrome (gradients, headline badge, watermark, progress bar)
            chrome_file = tmp_dir / f"scene_{idx:02d}_chrome.png"
            chrome_img = _render_static_chrome(
                width=width,
                height=height,
                headline=headline,
                channel_name=channel_name,
                scene_idx=idx,
                total_scenes=len(scenes),
                accent_hex=accent_hex,
            )
            chrome_img.save(chrome_file, "PNG")

            # 4. Render karaoke caption PNGs per spoken word
            chunks = _chunk_words(speech.words, max_words=4, max_chars=24)
            box_w = min(width - 40, 1020)
            box_h = 220
            cap_x = (width - box_w) // 2
            cap_y = int(height * 0.67) if height > width else int(height * 0.74)

            caption_overlays: list[tuple[Path, float, float]] = []
            c_idx = 0
            for ch_i, ch in enumerate(chunks):
                next_chunk_start = chunks[ch_i + 1][0].start if ch_i + 1 < len(chunks) else seg_dur
                for w_pos, wt in enumerate(ch):
                    start_t = max(0.0, wt.start)
                    if w_pos + 1 < len(ch):
                        next_t = ch[w_pos + 1].start
                    else:
                        next_t = min(seg_dur, wt.end + 0.15, next_chunk_start)
                    # Strictly end before the next overlay starts so two captions never overlap on one frame
                    end_t = max(start_t + 0.04, next_t - 0.005)
                    if ch_i + 1 < len(chunks) and w_pos + 1 == len(ch):
                        end_t = min(end_t, max(start_t + 0.02, next_chunk_start - 0.005))
                    cap_png = tmp_dir / f"scene_{idx:02d}_cap_{c_idx:03d}.png"
                    _render_karaoke_png(ch, w_pos, box_w, box_h, accent_rgb).save(cap_png, "PNG")
                    caption_overlays.append((cap_png, start_t, end_t))
                    c_idx += 1

            # 5. Build FFmpeg command for this scene segment
            seg_mp4 = tmp_dir / f"scene_{idx:02d}.mp4"
            cmd = [ffmpeg_exe, "-y", "-i", str(bg_file), "-i", str(chrome_file)]
            for cap_png, _, _ in caption_overlays:
                cmd += ["-i", str(cap_png)]
            audio_input_idx = 2 + len(caption_overlays)
            cmd += ["-i", str(speech.audio_path)]

            zp = _zoompan_expr(motion, frames, width, height)
            fc_parts = [f"[0:v]{zp},format=rgba[bg]", "[bg][1:v]overlay=0:0[v0]"]
            prev_label = "v0"
            for i_ov, (_p, st, et) in enumerate(caption_overlays):
                inp_i = 2 + i_ov
                next_label = f"v{i_ov + 1}"
                fc_parts.append(
                    f"[{prev_label}][{inp_i}:v]overlay={cap_x}:{cap_y}:enable='between(t,{st:.3f},{et:.3f})'[{next_label}]"
                )
                prev_label = next_label

            fc_parts.append(f"[{prev_label}]format=yuv420p[vout]")
            # Pad speech audio with silence to match exact segment duration
            fc_parts.append(
                f"[{audio_input_idx}:a]aresample=44100,aformat=channel_layouts=stereo,"
                f"apad=whole_dur={seg_dur:.3f}[aout]"
            )

            cmd += [
                "-filter_complex",
                ";".join(fc_parts),
                "-map",
                "[vout]",
                "-map",
                "[aout]",
                "-t",
                f"{seg_dur:.3f}",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "20",
                "-r",
                "30",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                str(seg_mp4),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
            if proc.returncode != 0:
                log_activity(video_id, "render_error", proc.stderr[-800:])
                raise RuntimeError(f"FFmpeg scene {idx} failed:\n{proc.stderr[-1000:]}")
            segment_paths.append(seg_mp4)

        # 6. Concatenate all segments
        concat_list = tmp_dir / "concat.txt"
        concat_list.write_text(
            "\n".join(f"file '{p.as_posix()}'" for p in segment_paths),
            encoding="utf-8",
        )
        merged_mp4 = tmp_dir / "merged.mp4"
        subprocess.run(
            [
                ffmpeg_exe,
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_list),
                "-c",
                "copy",
                str(merged_mp4),
            ],
            check=True,
            capture_output=True,
        )

        # 7. Mix subtle looping BGM under narration + fade out
        bgm_path = Path(job["bgm_path"]) if job.get("bgm_path") and Path(job["bgm_path"]).exists() else audio_assets["bgm"]
        fade_start = max(0.0, total_duration - 1.2)
        mix_cmd = [
            ffmpeg_exe,
            "-y",
            "-i",
            str(merged_mp4),
            "-stream_loop",
            "-1",
            "-i",
            str(bgm_path),
            "-filter_complex",
            (
                f"[1:a]aresample=44100,aformat=channel_layouts=stereo,"
                f"volume={bgm_volume:.3f},afade=t=in:st=0:d=0.8,"
                f"afade=t=out:st={fade_start:.3f}:d=1.2[bgm];"
                f"[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[aout]"
            ),
            "-map",
            "0:v",
            "-map",
            "[aout]",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(final_video_path),
        ]
        mix_proc = subprocess.run(mix_cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        if mix_proc.returncode != 0:
            # Fallback to voice-only video if BGM mix fails
            shutil.copy2(merged_mp4, final_video_path)

    # 8. Generate Thumbnail
    _render_thumbnail(
        bg_image_path=first_bg_path,
        title=job.get("thumbnail_title") or job.get("title", video_id),
        niche_label=job.get("niche_label") or job.get("niche", "SHORTS"),
        out_path=thumb_path,
        width=width,
        height=height,
        accent_hex=accent_hex,
    )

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
    log_activity(video_id, "render_complete", f"Rendered {total_duration:.1f}s -> {final_video_path.name}")
    # Automatically run Internal QA Department review before presenting to Owner
    from app.qa import run_qa_check

    run_qa_check(video_id)
    from app.db import get_video

    return get_video(video_id) or rec


def render_from_json_file(json_path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    if data.get("engine") == "viral_poster_v9":
        from app.renderer_v9 import render_viral_poster_v9

        return render_viral_poster_v9(data)
    if data.get("engine") == "gunsmith_100d_v8":
        from app.renderer_v8 import render_gunsmith_100d_v8

        return render_gunsmith_100d_v8(data)
    if data.get("engine") == "weapon_versus_v7":
        from app.renderer_v7 import render_weapon_versus_v7

        return render_weapon_versus_v7(data)
    if data.get("engine") == "tactical_map_v6":
        from app.renderer_v6 import render_tactical_map_v6

        return render_tactical_map_v6(data)
    if data.get("engine") == "screen_proof_v5":
        from app.renderer_v5 import render_screen_proof_v5

        return render_screen_proof_v5(data)
    if data.get("engine") == "cinema_v4" or "shots" in data:
        from app.renderer_v4 import render_cinema_v4

        return render_cinema_v4(data)
    if data.get("engine") == "doc_v3" or "beats" in data:
        from app.renderer_v3 import render_documentary_v3

        return render_documentary_v3(data)
    if data.get("engine") == "motion_v2" or any("visual_type" in sc for sc in data.get("scenes", [])):
        from app.motion_renderer import render_motion_video_v2

        return render_motion_video_v2(data)
    return render_video_job(data)

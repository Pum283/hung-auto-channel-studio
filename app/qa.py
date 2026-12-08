from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw

from app.db import PROJECT_ROOT, get_video, log_activity, update_video_fields

CONFIG_PATH = PROJECT_ROOT / "config" / "agency_config.json"


def _load_qa_policy() -> dict[str, Any]:
    if CONFIG_PATH.exists():
        try:
            return json.loads(CONFIG_PATH.read_text(encoding="utf-8")).get("qa_policy", {})
        except Exception:
            pass
    return {
        "min_duration_sec": 15,
        "max_shorts_duration_sec": 60,
        "forbidden_keywords": ["cá độ", "cờ bạc", "lừa đảo", "hack tài khoản"],
    }


def _probe_video_stream(ffmpeg_exe: str, video_path: Path) -> dict[str, Any]:
    proc = subprocess.run(
        [ffmpeg_exe, "-i", str(video_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    err = proc.stderr
    info: dict[str, Any] = {"width": 0, "height": 0, "duration": 0.0, "has_audio": False, "fps": 0.0}
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", err)
    if m_dur:
        info["duration"] = int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3))
    m_res = re.search(r"Video:.*?(\d{3,4})x(\d{3,4})", err)
    if m_res:
        info["width"] = int(m_res.group(1))
        info["height"] = int(m_res.group(2))
    m_fps = re.search(r"([\d.]+)\s*fps", err)
    if m_fps:
        info["fps"] = float(m_fps.group(1))
    info["has_audio"] = "Audio:" in err
    return info


def _extract_frame_rgb(ffmpeg_exe: str, video_path: Path, timestamp: float, out_path: Path) -> np.ndarray | None:
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-ss", f"{max(0.0, timestamp):.2f}",
            "-i", str(video_path), "-vframes", "1",
            "-vf", "scale=270:480:force_original_aspect_ratio=decrease",
            "-q:v", "4", str(out_path),
        ],
        capture_output=True,
    )
    if not out_path.exists():
        return None
    with Image.open(out_path) as im:
        return np.asarray(im.convert("RGB"), dtype=np.float32)


def _analyze_visual_quality(
    ffmpeg_exe: str,
    video_path: Path,
    duration: float,
    sheet_path: Path,
) -> dict[str, Any]:
    """
    Real pixel-level anti-slideshow visual inspection:
    - Samples 16 evenly spaced frames -> measures dark/black void ratio + color richness
    - Samples 8 short-interval frame pairs (t vs t+0.4s) in upper 70% frame -> measures real motion MAE
    - Generates a 4x4 storyboard contact sheet (output/<id>_qa_sheet.jpg) for human/agent eye-check
    """
    n_samples = 16
    with tempfile.TemporaryDirectory(prefix="qa_v2_") as tmp:
        tmp_dir = Path(tmp)
        frames: list[tuple[float, Image.Image, np.ndarray]] = []
        black_ratios: list[float] = []
        dark_void_frames = 0

        for i in range(n_samples):
            t = (i + 0.5) * (max(1.0, duration) / n_samples)
            fp = tmp_dir / f"f_{i:02d}.jpg"
            arr = _extract_frame_rgb(ffmpeg_exe, video_path, t, fp)
            if arr is None:
                continue
            # Analyze upper 75% visual area (exclude bottom caption zone)
            h = arr.shape[0]
            upper = arr[: int(h * 0.75), :, :]
            luma = 0.299 * upper[:, :, 0] + 0.587 * upper[:, :, 1] + 0.114 * upper[:, :, 2]
            black_frac = float(np.mean(luma < 24.0))
            black_ratios.append(black_frac)
            if black_frac > 0.62:
                dark_void_frames += 1
            with Image.open(fp) as im:
                frames.append((t, im.convert("RGB").copy(), arr))

        # Measure real frame-to-frame motion energy across 8 pairs (dt = 0.40s)
        motion_scores: list[float] = []
        for j in range(8):
            t1 = (j + 0.35) * (max(2.0, duration - 0.8) / 8.0)
            t2 = min(max(0.5, duration - 0.15), t1 + 0.40)
            a1 = _extract_frame_rgb(ffmpeg_exe, video_path, t1, tmp_dir / f"m1_{j}.jpg")
            a2 = _extract_frame_rgb(ffmpeg_exe, video_path, t2, tmp_dir / f"m2_{j}.jpg")
            if a1 is not None and a2 is not None and a1.shape == a2.shape:
                h = a1.shape[0]
                diff = np.abs(a2[: int(h * 0.72)] - a1[: int(h * 0.72)])
                motion_scores.append(float(np.mean(diff)))

        # Build 4x4 storyboard contact sheet for immediate eye verification
        if frames:
            cw, ch = frames[0][1].size
            sheet = Image.new("RGB", (cw * 4, ch * 4), (15, 17, 22))
            draw = ImageDraw.Draw(sheet)
            for idx, (t, img, _) in enumerate(frames[:16]):
                col = idx % 4
                row = idx // 4
                x0, y0 = col * cw, row * ch
                sheet.paste(img, (x0, y0))
                draw.rectangle([x0 + 4, y0 + 4, x0 + 78, y0 + 28], fill=(0, 0, 0))
                draw.text((x0 + 10, y0 + 9), f"{t:05.1f}s", fill=(255, 230, 0))
            sheet.save(sheet_path, quality=85)

    avg_black = float(np.mean(black_ratios)) if black_ratios else 1.0
    avg_motion = float(np.mean(motion_scores)) if motion_scores else 0.0
    return {
        "sampled_frames": len(frames),
        "avg_black_ratio": round(avg_black, 3),
        "dark_void_frames": dark_void_frames,
        "avg_motion_mae": round(avg_motion, 2),
        "sheet_path": str(sheet_path) if sheet_path.exists() else "",
    }


def run_qa_check(video_id: str) -> dict[str, Any]:
    """
    Strict Anti-Slideshow Visual & Motion QA V2:
    Blocks any PowerPoint-like video (too few cuts, black backgrounds, or static frames).
    """
    rec = get_video(video_id)
    if not rec:
        raise ValueError(f"Video not found: {video_id}")

    policy = _load_qa_policy()
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    checks: list[dict[str, Any]] = []
    score = 100
    critical_fail = False

    def add_check(name: str, passed: bool, detail: str, penalty: int = 15, critical: bool = False):
        nonlocal score, critical_fail
        checks.append({"name": name, "passed": passed, "detail": detail, "critical": critical})
        if not passed:
            score = max(0, score - penalty)
            if critical:
                critical_fail = True

    vpath = Path(rec.get("video_path") or "")
    tpath = Path(rec.get("thumbnail_path") or "")
    script = rec.get("script") or {}
    if not script and rec.get("script_path"):
        sp = Path(rec["script_path"])
        if sp.exists():
            try:
                script = json.loads(sp.read_text(encoding="utf-8"))
            except Exception:
                script = {}

    # 1. File integrity
    file_ok = vpath.exists() and vpath.stat().st_size > 150_000
    add_check(
        "File video MP4",
        file_ok,
        f"Dung lượng {vpath.stat().st_size / (1024*1024):.2f} MB" if file_ok else "Thiếu file video hoặc file rỗng",
        penalty=40,
        critical=True,
    )

    dur = float(rec.get("duration_sec") or 0)
    visual_metrics: dict[str, Any] = {}

    # 2. Stream probe + Real Pixel/Motion Audit
    if file_ok:
        meta = _probe_video_stream(ffmpeg_exe, vpath)
        expected = (1080, 1920) if rec.get("format") == "vertical_9x16" else (1920, 1080)
        res_ok = (meta["width"], meta["height"]) == expected
        add_check(
            "Độ phân giải chuẩn",
            res_ok,
            f"{meta['width']}x{meta['height']} (chuẩn {expected[0]}x{expected[1]})",
            penalty=20,
            critical=True,
        )
        add_check(
            "Âm thanh & Giọng đọc",
            meta["has_audio"],
            "Có track âm thanh AAC" if meta["has_audio"] else "Không tìm thấy âm thanh!",
            penalty=30,
            critical=True,
        )
        dur = meta["duration"] or dur
        min_d = float(policy.get("min_duration_sec", 15))
        max_d = float(policy.get("max_shorts_duration_sec", 60))
        if rec.get("format") == "vertical_9x16":
            dur_ok = min_d <= dur <= max_d
            add_check(
                "Thời lượng chuẩn Shorts/TikTok",
                dur_ok,
                f"{dur:.1f}s (chuẩn {min_d:.0f}s–{max_d:.0f}s)",
                penalty=15,
            )

        # 2B. ANTI-SLIDESHOW: Visual Cut Density (>= 12 cuts & <= 3.5s/cut)
        items = script.get("shots") or script.get("beats") or script.get("scenes") or []
        n_cuts = len(items) + (1 if script.get("poster") else 0)
        avg_cut_sec = (dur / max(1, n_cuts)) if n_cuts else 99.0
        cuts_ok = n_cuts >= 12 and avg_cut_sec <= 3.5
        add_check(
            "Mật độ cắt cảnh (Chống Slide)",
            cuts_ok,
            f"{n_cuts} cảnh (~{avg_cut_sec:.1f}s/cảnh; bắt buộc >=12 cảnh & <=3.5s/cảnh)",
            penalty=28,
            critical=True,
        )

        # 2D. STRICT SOURCE DIVERSITY & ANTI-REUSE (Owner Law: <= 2 cuts/source/video, <= 5 uses/source/channel)
        if items and isinstance(items[0], dict):
            from collections import Counter
            from app.db import get_conn

            default_src = str(script.get("gameplay_clip") or "").strip()
            shot_sources = [str(s.get("source_clip") or s.get("clip") or default_src).strip() for s in items]
            shot_sources = [s for s in shot_sources if s]
            if shot_sources:
                counts = Counter(shot_sources)
                max_in_video = max(counts.values())
                distinct_cnt = len(counts)
                max_vid_lim = int(policy.get("max_uses_per_source_in_video", 2))
                max_ch_lim = int(policy.get("max_uses_per_source_in_channel", 5))
                ch_id = str(rec.get("channel_id") or "")

                # Track & check channel-wide source usage in SQLite
                ch_over: list[str] = []
                with get_conn() as conn:
                    conn.execute(
                        """CREATE TABLE IF NOT EXISTS source_usage_log (
                            source_id TEXT NOT NULL,
                            channel_id TEXT NOT NULL,
                            video_id TEXT NOT NULL,
                            uses_in_video INTEGER NOT NULL,
                            PRIMARY KEY (source_id, channel_id, video_id)
                        )"""
                    )
                    for src, cnt in counts.items():
                        conn.execute(
                            """INSERT INTO source_usage_log (source_id, channel_id, video_id, uses_in_video)
                               VALUES (?, ?, ?, ?)
                               ON CONFLICT(source_id, channel_id, video_id) DO UPDATE SET uses_in_video=excluded.uses_in_video""",
                            (src, ch_id, video_id, cnt),
                        )
                        row = conn.execute(
                            "SELECT COUNT(*) FROM source_usage_log WHERE source_id = ? AND channel_id = ?",
                            (src, ch_id),
                        ).fetchone()
                        ch_uses = int(row[0] if row else 0)
                        if ch_uses > max_ch_lim:
                            ch_over.append(f"{Path(src).name} ({ch_uses}/{max_ch_lim})")

                src_ok = (max_in_video <= max_vid_lim) and (len(ch_over) == 0)
                detail = (
                    f"{distinct_cnt} nguồn khác nhau | tối đa {max_in_video} lần/nguồn trong video (chuẩn <= {max_vid_lim})"
                    + (f" | Vượt giới hạn kênh: {', '.join(ch_over)}" if ch_over else f" | Mọi nguồn <= {max_ch_lim} video/kênh")
                )
                add_check(
                    "Đa dạng nguồn hình ảnh (Chống trùng Source)",
                    src_ok,
                    detail,
                    penalty=30,
                    critical=True,
                )

        # 2C. ANTI-BLACK-VOID & REAL MOTION ENERGY
        sheet_path = vpath.with_name(f"{video_id}_qa_sheet.jpg")
        visual_metrics = _analyze_visual_quality(ffmpeg_exe, vpath, dur, sheet_path)

        black_ok = visual_metrics["avg_black_ratio"] <= 0.42 and visual_metrics["dark_void_frames"] <= 2
        add_check(
            "Nền hình ảnh thật (Cấm nền đen trơn)",
            black_ok,
            f"Tỷ lệ pixel tối {visual_metrics['avg_black_ratio']*100:.1f}% | Khung đen: {visual_metrics['dark_void_frames']}/16",
            penalty=30,
            critical=True,
        )

        motion_ok = visual_metrics["avg_motion_mae"] >= 6.0
        add_check(
            "Năng lượng chuyển động thật (Pixel Motion)",
            motion_ok,
            f"Motion MAE = {visual_metrics['avg_motion_mae']:.2f} (bắt buộc >= 6.00; slide tĩnh thường < 5.0)",
            penalty=28,
            critical=True,
        )

    # 3. Thumbnail
    thumb_ok = tpath.exists() and tpath.stat().st_size > 10_000
    add_check("Ảnh Thumbnail", thumb_ok, "Có sẵn thumbnail PNG" if thumb_ok else "Thiếu thumbnail", penalty=10)

    # 4. Metadata SEO
    title = (rec.get("title") or "").strip()
    title_ok = 10 <= len(title) <= 95
    add_check("Độ dài tiêu đề SEO", title_ok, f"{len(title)} ký tự (tối ưu 10–95)", penalty=10)

    tags = rec.get("hashtags") or []
    tags_ok = 3 <= len(tags) <= 12
    add_check("Bộ Hashtag", tags_ok, f"{len(tags)} hashtag (khuyến nghị 3–12)", penalty=5)

    # 5. Content safety
    text_items = script.get("shots") or script.get("beats") or script.get("scenes") or []
    full_text = " ".join(
        [title, rec.get("description", "")] + [str(s.get("narration", "")) for s in text_items]
    ).lower()
    hits = [kw for kw in policy.get("forbidden_keywords", []) if kw.lower() in full_text]
    add_check(
        "Chính sách cộng đồng YouTube/TikTok",
        len(hits) == 0,
        "An toàn, không có từ khóa vi phạm" if not hits else f"Phát hiện từ nhạy cảm: {', '.join(hits)}",
        penalty=35,
        critical=True,
    )

    qa_status = "passed" if (score >= 85 and not critical_fail) else ("warning" if score >= 65 and not critical_fail else "failed")
    report = {
        "score": score,
        "status": qa_status,
        "critical_fail": critical_fail,
        "visual_metrics": visual_metrics,
        "checks": checks,
    }
    update_video_fields(video_id, qa_score=score, qa_status=qa_status, qa_report_json=report)
    log_activity(video_id, "qa_checked", f"QA V2 score={score}/100 ({qa_status})")
    return report

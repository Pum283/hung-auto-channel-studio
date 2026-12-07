from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

import imageio_ffmpeg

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


def run_qa_check(video_id: str) -> dict[str, Any]:
    """Automated internal QA review before submitting video to the Owner (Chief Editor)."""
    rec = get_video(video_id)
    if not rec:
        raise ValueError(f"Video not found: {video_id}")

    policy = _load_qa_policy()
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    checks: list[dict[str, Any]] = []
    score = 100

    def add_check(name: str, passed: bool, detail: str, penalty: int = 15):
        nonlocal score
        checks.append({"name": name, "passed": passed, "detail": detail})
        if not passed:
            score = max(0, score - penalty)

    vpath = Path(rec.get("video_path") or "")
    tpath = Path(rec.get("thumbnail_path") or "")

    # 1. File integrity
    file_ok = vpath.exists() and vpath.stat().st_size > 100_000
    add_check(
        "File video MP4",
        file_ok,
        f"Dung lượng {vpath.stat().st_size / (1024*1024):.2f} MB" if file_ok else "Thiếu file video hoặc file rỗng",
        penalty=40,
    )

    # 2. Stream probe (resolution, audio, duration)
    if file_ok:
        meta = _probe_video_stream(ffmpeg_exe, vpath)
        expected = (1080, 1920) if rec.get("format") == "vertical_9x16" else (1920, 1080)
        res_ok = (meta["width"], meta["height"]) == expected
        add_check(
            "Độ phân giải chuẩn",
            res_ok,
            f"{meta['width']}x{meta['height']} (chuẩn {expected[0]}x{expected[1]})",
            penalty=20,
        )
        add_check(
            "Âm thanh & Giọng đọc",
            meta["has_audio"],
            "Có track âm thanh AAC" if meta["has_audio"] else "Không tìm thấy âm thanh!",
            penalty=30,
        )
        dur = meta["duration"] or float(rec.get("duration_sec") or 0)
        min_d = float(policy.get("min_duration_sec", 15))
        max_d = float(policy.get("max_shorts_duration_sec", 60))
        if rec.get("format") == "vertical_9x16":
            dur_ok = min_d <= dur <= max_d
            add_check(
                "Thời lượng chuẩn Shorts/TikTok",
                dur_ok,
                f"{dur:.1f}s (khuyến nghị {min_d:.0f}s–{max_d:.0f}s)",
                penalty=15,
            )
        else:
            add_check("Thời lượng video ngang", dur >= min_d, f"{dur:.1f}s", penalty=10)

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

    # 5. Content safety / forbidden keywords
    scenes = (rec.get("script") or {}).get("scenes") or []
    full_text = " ".join(
        [title, rec.get("description", "")] + [s.get("narration", "") + " " + s.get("headline", "") for s in scenes]
    ).lower()
    hits = [kw for kw in policy.get("forbidden_keywords", []) if kw.lower() in full_text]
    add_check(
        "Chính sách cộng đồng YouTube/TikTok",
        len(hits) == 0,
        "An toàn, không có từ khóa vi phạm" if not hits else f"Phát hiện từ nhạy cảm: {', '.join(hits)}",
        penalty=35,
    )

    qa_status = "passed" if score >= 80 else ("warning" if score >= 60 else "failed")
    report = {"score": score, "status": qa_status, "checks": checks}
    update_video_fields(video_id, qa_score=score, qa_status=qa_status, qa_report_json=report)
    log_activity(video_id, "qa_checked", f"QA score={score}/100 ({qa_status})")
    return report

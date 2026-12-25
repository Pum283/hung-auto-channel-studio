"""Video NGANG 16:9 (engine long_16x9_v1): khuôn wave riêng, build, dựng, cổng kiểm riêng, ảnh bìa 1280x720, đăng.

Quản lý 23/12/2026; Giám đốc duyệt làm video ngang và duyệt giao diện mẫu 27 s. RIÊNG với luồng Short: không sửa
wave/build/render/qa/redflags/renderer_v9 của Short. Dùng chung với Short:
  - DB (bảng videos; format = "horizontal_16x9"),
  - jobs/<id>.json (nên video_stale chặn được file cũ hơn kịch bản),
  - lịch đăng (schedule.resolve_slot): tối đa 2 video mỗi kênh mỗi ngày, tính chung Short và ngang.

KHUÔN WAVE — waves/long_<tên>.json:
  {"wave": "long_d01", "format": "horizontal_16x9", "videos": [{
     "id": "long_d01_...",            bắt buộc bắt đầu bằng "long_"
     "channel": "D",                  A/B/C/D
     "title": "...", "hashtags": ["usarmy", ...],      KHÔNG có #Shorts
     "description": "Mở bài ...",     có thể chứa [[CHAPTERS]] / [[SOURCES]]; thiếu thì tự nối vào cuối
     "voice"/"rate"/"accent_color"/"bgm_volume"/"segment_sec": tùy chọn (mặc định theo kênh, đọc +12 %)
     "thumbnail": {"bg_clip": "assets/...mp4", "bg_at": 3.0 | "bg_image": "...jpg", "kicker": "", "line1": "",
                   "line2": "", "badge": "", "text_scale": 1.0 (tùy chọn, 0,6–1,6: nhân cỡ chữ + bề rộng khối chữ)},
     "short_spinoffs": ["mil_d40_..."],    Short tách ra từ CHÍNH bài này (ngoại lệ dùng lại cảnh)
     "can_giua": true    tùy chọn: bảng ít hàng / khối bảng số căn giữa khoảng trống dọc (bài không khai: như cũ)
     "chapters": [{"title": "Tên chương", "card": true,
                   "nen": "assets/long_nen_chuong/...jpg", "nen_credit": "..." (tùy chọn: ảnh nền chương — làm mờ, tối,
                   trôi chậm sau thẻ chương + cảnh đồ họa chữ của chương; cảnh ghi "nen": "" để tắt; nen_credit hiện ở
                   dòng nguồn + mô tả, bỏ được khi ảnh do đội tự vẽ), "scenes": [
        {"type": "clip", "source_clip": "assets/...mp4", "clip_offset": 2.0, "label": "nhãn nguồn trên hình",
         "narration": "lời", "source": "dvids:975010" | {"id","url","credit"}   (thiếu thì đọc manifest của pool)},
        {"type": "stat", "narration": "...", "data": {"kicker","big","label","rows":[{"value","label"}],"source"}},
        {"type": "compare", "narration": "...", "data": {"title","metric","unit","items":[{"name","value","label",
                                                          "note"}],"source"}},
        {"type": "quote", "data": {"kicker", "text" (≤ 140 ký tự), "who", "role", "source"}},
        {"type": "timeline", "data": {"title","kicker","items":[{"when","text","cue"}] (2–6),"focus": n,"reveal","source"}},
        {"type": "layers", "data": {"title","kicker" (mặc định "LAYER n OF N"),"layers":[{"name","range"}] (TRONG → NGOÀI,
                                    2–5),"on": n | [n,…] | "all","center": "BASE","source"}},
        {"type": "table", "data": {"title","columns":[…] (2–4),"rows":[[…] | {"cells":[…],"cue":"từ","img":"assets/…png"}] (1–6),
                                   (img: ảnh nhỏ đầu hàng, vd. assets/df_wiki_sung/trim/…; có img thì cần "img_credit")
                                   "reveal": "all" | "step" | "cue","upto": n,"widths":[…],"source"}},
        {"type": "map", "data": {"title","kicker","source", "zones":[{"name" (≤ 22),"x","y","pos"}] (≤ 16),
                                 "points":[{"kind","label" (≤ 18),"x","y","pos","cue"}] (≤ 24),
                                 "on": n | [n,…] | "all" | tên loại | tên khu, "arrows":[{"from":[x,y],"to":[x,y],"text",
                                 "bend","text_at"}] (≤ 4), "side":[{"kind","text"}] (≤ 4), "side_title",
                                 "legend": {"kind": "tên hiện"}, "aspect": 1.0–2.2 (mặc định 1.6),
                                 "bg": "assets/…jpg" + "bg_credit" (ảnh nền làm mờ, tùy chọn)}},
        {"type": "flight", "data": {"title","kicker","source","ground": y,"sea": y,"ground_label","sea_label","note",
                                    "nodes":[{"id","kind","label","sub","x","y" (0–100 | "ground" | "sea"),"size","flip",
                                              "pos","cue"}] (1–8),
                                    "paths":[{"from","to" (id nút | [x, y]),"shape": straight|arc|curve|wire|wave,"lift",
                                              "bend","tone","dash","arrow","label","pos","cue","draw"}] (≤ 6)}},
        {"type": "geo", "data": {"title","kicker","source","note","base": "us" | "none",
                                 "places":[{"name","sub","lat","lon" (us) | "x","y" (none),"kind","size","pos","cue"}] (1–12),
                                 "links":[{"from","to" (tên | [lat, lon] | [x, y]),"label","tone","dash","arrow","cue"}] (≤ 6),
                                 "rings":[{"at","miles" (us) | "r" 2–60 (none),"label","note","tone","orbit": kind,"cue"}] (≤ 3),
                                 "bg" + "bg_credit" (ảnh nền phạm vi công cộng, tùy chọn)}},
        {"type": "cycle", "data": {"title","kicker","source","note","unit","axis_label","axis": false,
                                   "phases":[{"name","value" (> 0),"unit","label","tone","cue"}] (2–5),"repeat": 1–4,
                                   "alternate": {"on": số phase,"items":[{"name","color"}] (1–4),"cue"},
                                   "loop": false,"loop_label"}}]}]}]}
  Cảnh clip thêm được "caption": "$831M" | {"text","sub","source","at": giây | "cue": "từ trong lời"} (thẻ chữ góc dưới
  trái; có chữ số thì bắt buộc "source"). "cue" = từ/cụm có trong lời đọc của cảnh: dòng/mốc/thẻ hiện đúng lúc đọc tới.
  Cảnh đồ họa kề nhau cùng nhóm (stat cùng kicker, layers cùng danh sách lớp, table cùng tiêu đề + cột, map cùng tiêu
  đề + khu) được nối liền.
  map: x, y thang 0–100 (0,0 = góc trên trái); "kind" của điểm: fixed, conditional, lever, random, paid, elevator,
  mission, boss, spawn (mỗi loại 1 biểu tượng + màu cố định; chú thích tự hiện ở cột phải). Không đồ lại ảnh bản đồ.
  Biểu tượng loại trong chữ: viết "[[paid]] Bờ sông" trong ô bảng, nhãn/ô của bảng số, chữ mốc thời gian, chữ "side".
  Cảnh THIẾU clip: "source_clip": "" + "missing": true (hoặc "note" bắt đầu bằng "THIẾU") → build chỉ cảnh báo, render chặn.
  Sơ đồ vẽ flight / geo / cycle: kind = launcher, target, tank, aircraft, sub, ship, squad, drone, base, port, station,
  dot; tone = accent, gold, blue, white, green, red, orange, grey, navy, slate hoặc #rrggbb. Luôn ghi "Illustrative,
  not to scale" góc dưới phải (data.note đổi chữ, "" để tắt). geo "us": viền 48 bang giản lược tự vẽ, tọa độ thật.
  Trường "note" (cảnh) và "script_ref" (video) chỉ để người đọc: máy bỏ qua.

CỔNG KIỂM RIÊNG (gate): L1 1920x1080@30 + có tiếng; L2 thời lượng 4–10 phút (thử nghiệm 4–6 phút: quá 6 là vàng);
L3 45–100 cảnh nội dung; L4 cảnh quay A/B ≤ 6 s; L5 phần tự làm (bảng số + sơ đồ) ≥ 30 % (A/B ≥ 40 %);
L6 câu miễn trừ Proxima ở đầu video A/B; L7 đủ nguồn (cảnh quay, số liệu, nguồn có trong mô tả, mốc chương đúng);
L8 dải đen 4 cạnh trên khung 16:9; L9 cảnh không vượt độ dài clip (không lặp); L10 dùng lại cảnh (Quản lý 23/12 tối,
chỉ cho video long_): clip của Short cùng kênh dùng được khi Short đã lên sóng ≥ 14 ngày trước ngày đăng bài ngang và
đoạn giây trùng với Short ≤ 10 % thời lượng bài; mỗi clip tối đa 2 lần trong bài, lần hai đoạn khác; không dùng chung
clip giữa hai video ngang; Short tách từ chính bài (short_spinoffs) được miễn; L11 không #Shorts; L12 QA mắt soi TOÀN KHUNG 16:9 từng cảnh quay
(watermark, con dấu, nút, chữ) — không dùng lại kết quả soi của Short (ghi chú manifest chỉ đúng với khung dọc 9:16);
L13 bố cục đồ họa (24/12): dựng thử bằng trình duyệt, chữ tiêu đề chương không chạm vạch/chấm, nét vẽ / vòng / nhãn
của sơ đồ flight, geo, cycle, map không vào vùng tiêu đề — kiểm cả lúc build (ĐỎ, chưa ghi job) lẫn ở cổng.
Máy không dò được logo/con dấu/chữ cháy trên khung ngang (thử 23/12: con dấu xoay WSMR không bắt được, cạnh thiết bị
báo nhầm) → lệnh qa xuất bảng khung toàn cảnh + phóng 4 góc cho từng cảnh quay, người soi kết luận bằng lệnh eye.

Lệnh:
  python -m app.pipeline.long_video build  <wave> [--only id] [--dry-run] [--sync-meta]
  python -m app.pipeline.long_video plan   <wave> [--only id]
  python -m app.pipeline.long_video render <wave> --only id [--segment N]... [--all | --assemble] [--dry-run]
  python -m app.pipeline.long_video render <wave> --only id --all --draft     (bản nháp: không build, không ghi DB)
  python -m app.pipeline.long_video render <wave> --only id --cloud [--draft] [--dry-run] [--wait-min 90]
      (dựng trên GitHub: cloud_render_long.yml, mỗi đoạn 1 máy rồi ghép; tải thành phẩm về như dựng tại máy)
  python -m app.pipeline.long_video thumb  <wave> [--only id] [--force] [--dry-run]
  python -m app.pipeline.long_video qa     <video_id> [--dry-run]
  python -m app.pipeline.long_video eye    <video_id> pass|fail --note "..." [--by tên] [--dry-run]
  python -m app.pipeline.long_video gate   <video_id>
  python -m app.pipeline.long_video selftest
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from app.pipeline import config
from app.pipeline.common import PipelineError, get_rec, iso_z, log, now_utc, read_json

ENGINE = "long_16x9_v1"
LONG_FORMAT = "horizontal_16x9"
QA_VERSION = "long_v1"
ID_PREFIX = "long_"
SCENE_TYPES = ("clip", "stat", "compare", "quote", "timeline", "layers", "table", "map", "flight", "geo", "cycle")
SELF_MADE = ("stat", "compare", "quote", "timeline", "layers", "table", "map", "flight", "geo", "cycle")   # đồ họa tự làm (thẻ chương KHÔNG tính)
AB_KEYS = ("A", "B")
RULES = {
    "w": 1920, "h": 1080, "fps": 30.0,
    "min_sec": 240.0, "trial_max_sec": 375.0, "max_sec": 615.0,
    "min_scenes": 45, "max_scenes": 100,
    "ab_clip_max_sec": 6.0, "cd_clip_warn_sec": 10.0,
    "self_share": 0.30, "self_share_ab": 0.40,
    "bar_block_px": 16.0, "bar_warn_px": 6.0,
    "thumb_w": 1280, "thumb_h": 720, "thumb_max_bytes": 1_850_000,   # < 2 MB; publisher nén lại nếu > 1,85 MB
    "desc_max": 5000, "chapter_min_sec": 10.0, "chapters_min": 3,
    "quote_max_chars": 140, "map_zone_chars": 22, "map_label_chars": 18, "map_max_zones": 16, "map_max_points": 24,
    "reuse_gap_days": 14, "reuse_overlap_max": 0.10, "reuse_max_per_clip": 2,
}
DEFAULT_RATE = {"en": "+12%", "vi": "+15%"}
# Ước độ dài trước khi dựng (Quản lý 24/12): ước theo chữ của 3 bài EN đã dựng DƯ 0–8 % (C3 +8, D1 +0, D3 +8) → EN:
# ĐỎ khi ước < 240 s (thật chắc chắn thiếu) hoặc > 665 s (615 × 1,08); ±8 % quanh 240 / 375 / 615 → vàng.
LEN_EST = {"over": 0.08, "red_hi": 665.0, "marks": (240.0, 375.0, 615.0)}
# Tiếng Việt đọc theo âm tiết: hiệu chỉnh 24/12 từ 146 mp3 thẻ số (edge-tts vi-VN-NamMinhNeural +40 %) trong bộ đệm
# E:/ACS_tam/tmp/sokeo/_tts — mp3 ≈ a + b·âm tiết chữ + c·mỗi số + d·mỗi chữ số (sai số câu TB 0,47 s, tổng ±0); quy đổi
# sang rate của bài theo (1 + 0,40) / (1 + rate). CHƯA đối chiếu với bài ngang VI đã dựng → chỉ VÀNG, không chặn.
VI_TTS_FIT = {"a": 0.86, "b": 0.213, "c": 0.504, "d": 0.114, "rate": 0.40}


def _rate_frac(rate: str) -> float:
    m = re.match(r"\s*([+-]?\d+(?:\.\d+)?)\s*%\s*$", str(rate or ""))
    return float(m.group(1)) / 100.0 if m else 0.0


def len_est_scene(s: dict, lang: str, rate: str) -> float:
    """Ước độ dài một cảnh cho luật độ dài: EN như cũ (0,6 + từ / 2,6); VI theo âm tiết đã hiệu chỉnh + đúng rate."""
    from app import renderer_long as RL

    t = s.get("type", "clip")
    words = str(s.get("narration") or "").split()
    if lang != "vi":
        return max(RL.MIN_DUR.get(t, 3.0), 0.6 + len(words) / 2.6)
    nums = [w for w in words if re.search(r"\d", w)]
    digits = sum(len(re.findall(r"\d", w)) for w in nums)
    k = (1 + VI_TTS_FIT["rate"]) / (1 + _rate_frac(rate))
    mp3 = (VI_TTS_FIT["a"] + k * (VI_TTS_FIT["b"] * (len(words) - len(nums)) + VI_TTS_FIT["c"] * len(nums)
                                  + VI_TTS_FIT["d"] * digits)) if words else 0.0
    return max(RL.MIN_DUR.get(t, 3.0), RL.LEAD + mp3 + RL.TAIL)


def len_est_flags(p: str, est: float, lang: str) -> tuple[list[str], list[str]]:
    """(lỗi, cảnh báo) cho độ dài ước của cả bài. VI: chỉ cảnh báo (mốc chưa đối chiếu bài VI đã dựng)."""
    errs: list[str] = []
    warns: list[str] = []
    lo, hi, ov = RULES["min_sec"], LEN_EST["red_hi"], LEN_EST["over"]
    tag = " (VI: ước theo âm tiết, chưa đối chiếu bài VI đã dựng — chỉ cảnh báo)" if lang == "vi" else ""
    out = warns if lang == "vi" else errs
    if est < lo:
        out.append(f"{p} độ dài ước {est / 60:.1f} phút ({est:.0f} s) < 4 phút — ước theo chữ dư 0–8 % nên bản dựng "
                   f"chắc chắn thiếu{tag}")
    elif est > hi:
        out.append(f"{p} độ dài ước {est / 60:.1f} phút ({est:.0f} s) > {hi:.0f} s (615 × 1,08) — bản dựng chắc chắn "
                   f"quá 10 phút{tag}")
    else:
        near = [m for m in LEN_EST["marks"] if abs(est - m) <= m * ov]
        if near:
            warns.append(f"{p} độ dài ước {est / 60:.1f} phút ({est:.0f} s) sát ngưỡng {near[0]:.0f} s (±8 %) — "
                         f"đo lại sau khi có giọng{tag}")
        elif est > RULES["trial_max_sec"]:
            warns.append(f"{p} độ dài ước {est / 60:.1f} phút — giai đoạn thử là 4–6 phút{tag}")
    return errs, warns
TIKTOK_SKIP = "skip_long"                # video ngang không đăng TikTok (autopub chỉ nhặt tiktok_status rỗng/lỗi)
CHAPTERS_MARK, SOURCES_MARK = "[[CHAPTERS]]", "[[SOURCES]]"
HEAD = {"en": {"chapters": "Chapters:", "sources": "Sources & credits:", "data": "Data"},
        "vi": {"chapters": "Mốc thời gian:", "sources": "Nguồn hình và số liệu:", "data": "Số liệu"}}
DOD_NOTE = ("The appearance of U.S. Department of Defense (DoD) visual information does not imply or constitute "
            "DoD endorsement.")
_TS_LINE = re.compile(r"^\s*(\d{1,2}:)?\d{1,2}:\d{2}\s+\S")
_SHORTS = re.compile(r"(?i)#shorts\b")


# ================================================================ wave / job
def wave_file(arg: str) -> Path:
    p = Path(arg)
    if p.suffix == ".json" and p.exists():
        return p
    name = arg if arg.startswith(ID_PREFIX) else ID_PREFIX + arg
    return config.WAVES_DIR / f"{name}.json"


def load_wave(arg: str) -> dict:
    path = wave_file(arg)
    if not path.exists():
        raise PipelineError(f"Chưa có file wave ngang: {path}")
    data = read_json(path, {})
    data.setdefault("wave", path.stem)
    if not str(data["wave"]).startswith(ID_PREFIX):
        raise PipelineError(f"{path.name}: wave video ngang phải tên long_* (đang là {data['wave']!r})")
    if (data.get("format") or LONG_FORMAT) != LONG_FORMAT:
        raise PipelineError(f"{path.name}: format phải là {LONG_FORMAT}")
    if not isinstance(data.get("videos"), list) or not data["videos"]:
        raise PipelineError(f"{path.name}: thiếu danh sách 'videos'")
    return data


def select(data: dict, only: list[str] | None) -> list[dict]:
    vids = data["videos"]
    if not only:
        return [v for v in vids if not v.get("backup")]
    want = set(only)
    out = [v for v in vids if v.get("id") in want or (not v.get("backup") and str(v.get("channel", "")).upper() in
                                                       {w.upper() for w in want})]
    if not out:
        raise PipelineError(f"--only {only} không khớp video nào trong wave")
    return out


def channel(v: dict) -> config.Channel:
    return config.get_channel(v.get("channel") or v.get("channel_id") or "")


def jobs_dir() -> Path:
    return (config.SANDBOX or config.ROOT) / "jobs"


def job_path(vid: str) -> Path:
    return jobs_dir() / f"{vid}.json"


def out_dir(vid: str) -> Path:
    return config.OUTPUT_DIR / "long" / vid


def _abs(p: str | Path) -> Path:
    p = Path(p)
    return p if p.is_absolute() else config.ROOT / p


def manifest_entry(clip: str | Path) -> dict:
    """Mục của clip trong manifest pool (manifest_*.json cùng thư mục), {} nếu không có."""
    p = _abs(clip)
    for mf in sorted(p.parent.glob("manifest*.json")):
        try:
            data = json.loads(mf.read_text(encoding="utf-8"))
        except Exception:
            continue
        for c in data.get("clips") or []:
            if str(c.get("file") or "") == p.name:
                return c
    return {}


def resolve_source(scene: dict) -> dict:
    """{"id", "url", "credit"} của cảnh quay: lấy từ scene.source, thiếu thì đọc manifest pool. {} = không rõ nguồn."""
    s = scene.get("source")
    if isinstance(s, dict) and (s.get("id") or s.get("url")):
        out = {"id": str(s.get("id") or ""), "url": str(s.get("url") or ""), "credit": str(s.get("credit") or "")}
    elif isinstance(s, str) and s.strip():
        out = {"id": s.strip(), "url": "", "credit": ""}
    else:
        out = {}
    m = manifest_entry(scene.get("source_clip") or "") if scene.get("source_clip") else {}
    if m:
        mid = str(m.get("origin_id") or (f"dvids:{m['dvids_id']}" if m.get("dvids_id") else ""))
        out.setdefault("id", mid)
        out["id"] = out.get("id") or mid
        out["url"] = out.get("url") or str(m.get("url") or "")
        if not out.get("credit"):
            bits = [str(m.get("title") or "").strip(), str(m.get("author") or "").strip()]
            out["credit"] = " — ".join(b for b in bits if b)
        out["license"] = str(m.get("license") or "")
    return out if (out.get("id") or out.get("url")) else {}


def is_missing(s: dict) -> bool:
    """Cảnh quay chưa có clip, Biên kịch ghi rõ là THIẾU (để trống source_clip + "missing": true / note "THIẾU…")."""
    if s.get("type", "clip") != "clip" or str(s.get("source_clip") or "").strip():
        return False
    return bool(s.get("missing")) or str(s.get("note") or "").strip().casefold().startswith("thiếu")


def caption_of(s: dict) -> dict:
    c = s.get("caption")
    if not c:
        return {}
    return {"text": c} if isinstance(c, str) else dict(c)


def flat_scenes(job: dict) -> list[dict]:
    """Cảnh nội dung theo thứ tự (không gồm thẻ chương), kèm số chương."""
    out = []
    for ci, ch in enumerate(job.get("chapters") or [], 1):
        for sc in ch.get("scenes") or []:
            out.append({**sc, "chapter_no": ci})
    return out


def build_job(wave: str, v: dict) -> dict:
    ch = channel(v)
    lang = v.get("language") or ch.language
    chapters = []
    sources: list[dict] = []
    seen: set[str] = set()
    data_src: list[str] = []
    for c in v.get("chapters") or []:
        scenes = []
        for sc in c.get("scenes") or []:
            s = dict(sc)
            s.setdefault("type", "clip")
            if s["type"] == "clip":
                cs = str(caption_of(s).get("source") or "").strip()
                if cs and cs not in data_src:
                    data_src.append(cs)
                src = resolve_source(s) if s.get("source_clip") else {}
                if src:
                    s["source"] = src
                    key = src.get("id") or src.get("url")
                    if key not in seen:
                        seen.add(key)
                        sources.append(src)
            else:
                for ds in (str((s.get("data") or {}).get("source") or "").strip(),
                           str((s.get("data") or {}).get("bg_credit") or "").strip() if s["type"] in ("map", "geo")
                           else ""):
                    if ds and ds not in data_src:
                        data_src.append(ds)
            if s["type"] == "table" and str((s.get("data") or {}).get("img_credit") or "").strip():
                ic = str(s["data"]["img_credit"]).strip()       # nguồn ảnh đầu hàng bảng → khối nguồn mô tả
                if any(isinstance(r, dict) and r.get("img") for r in s["data"].get("rows") or []) and ic not in data_src:
                    data_src.append(ic)
            scenes.append(s)
        nc = str(c.get("nen_credit") or "").strip()
        if str(c.get("nen") or "").strip() and nc and nc not in data_src:       # nguồn ảnh nền chương → khối nguồn mô tả
            data_src.append(nc)
        chapters.append({**{k: c[k] for k in c if k != "scenes"}, "scenes": scenes})
    job = {
        "id": v["id"], "engine": ENGINE, "format": LONG_FORMAT, "wave": wave, "channel_id": ch.id,
        "language": lang, "voice": v.get("voice") or ch.voice, "rate": v.get("rate") or DEFAULT_RATE.get(lang, "+12%"),
        "accent_color": v.get("accent_color") or "#FFC400", "bgm_volume": float(v.get("bgm_volume") or 0.10),
        "segment_sec": float(v.get("segment_sec") or 75.0), "niche": "military" if ch.kind == "mil" else "gaming",
        "title": str(v.get("title") or "").strip(), "hashtags": [str(h).lstrip("#") for h in v.get("hashtags") or []],
        "description_intro": str(v.get("description") or "").strip(),
        "chapters": chapters, "sources": sources, "data_sources": data_src,
        "short_spinoffs": list(v.get("short_spinoffs") or []), "thumbnail": dict(v.get("thumbnail") or {}),
        "sample": bool(v.get("sample")),
    }
    if "disclaimer" in v:
        job["disclaimer"] = v["disclaimer"]
    if v.get("can_giua"):       # bảng ít hàng / bảng số căn giữa khoảng trống (Quản lý 24/12, chỉ bài khai)
        job["can_giua"] = True
    job["description"] = compose_description(job)
    return job


def job_text(job: dict) -> str:
    return json.dumps(job, ensure_ascii=False, indent=2)


DESC_BUILD_MAX = 4900          # build ĐỎ khi mô tả (tính cả mốc chương ước) vượt mức này; cổng L7 chặn ở desc_max 5000
_TOK = re.compile(r"[a-z0-9]+")
_TOK_SKIP = {"via", "and", "the", "of", "a", "an", "on", "in", "for", "to", "also", "s", "see", "from"}
_DVIDS_NUM = re.compile(r"^(?:dvids:)?(\d+)$")


def _toks(s: str) -> set[str]:
    return {w for w in _TOK.findall(str(s).lower()) if w not in _TOK_SKIP}


def data_items(job: dict, context: str = "") -> list[str]:
    """Các mục "Data:" sau khi GỘP TRÙNG (Quản lý 24/12, mô tả D1 5.147 ký tự): tách từng nguồn theo ';', bỏ mục lặp
    lại, và bỏ mục mà mọi từ khóa (chữ/số, trừ từ nối) đã nằm trong MỘT dòng của phần mô tả còn lại (danh sách
    Reports/Links của Biên kịch, dòng nguồn hình). Vd "CRS IF12397, Apr. 2026" khi đã có dòng "CRS IF12397, … Apr. 28,
    2026: https://…"; "U.S. Air Force, 2010" khi đã có "U.S. Air Force, Coronet missions (2010): https://…"."""
    lines = [_toks(ln) for ln in str(context or "").splitlines() if ln.strip()]
    out: list[str] = []
    seen: set[frozenset] = set()
    for d in job.get("data_sources") or []:
        for item in (x.strip(" .") for x in str(d).split(";")):
            tk = frozenset(_toks(item))
            if not item or not tk or tk in seen:
                continue
            seen.add(tk)
            if any(tk <= ln for ln in lines):
                continue
            out.append(item)
    # mục nằm gọn trong mục dài hơn đã giữ (vd "USAF fact sheet, KC-135" ⊂ "USAF fact sheet, KC-135, 2014") → bỏ
    keep = [x for x in out if not any(x != y and _toks(x) < _toks(y) for y in out)]
    return keep


def sources_block(job: dict, context: str = "", compact: bool = False) -> str:
    """Khối nguồn. context = phần mô tả còn lại (để gộp trùng mục "Data:"). compact: gộp các clip DVIDS KHÔNG có
    dòng ghi công (chỉ mã + đường dẫn chuẩn) thành 1 dòng, vẫn giữ nguyên mã từng nguồn (cổng L7 tìm đúng mã)."""
    h = HEAD.get(job.get("language") or "en", HEAD["en"])
    lines = [h["sources"]]
    bare: list[str] = []
    for s in job.get("sources") or []:
        sid, url, cred = str(s.get("id") or ""), str(s.get("url") or ""), str(s.get("credit") or "")
        m = _DVIDS_NUM.match(sid)
        if compact and not cred and m and url.rstrip("/") in ("", f"https://www.dvidshub.net/video/{m.group(1)}"):
            bare.append(sid)
            continue
        bits = [cred, sid, url]
        lines.append("- " + " | ".join(b for b in bits if b))
    if bare:
        lines.append("- DVIDS video (www.dvidshub.net/video/<number>): " + ", ".join(bare))
    items = data_items(job, context + "\n" + "\n".join(lines))
    if items:
        lines.append(f"- {h['data']}: " + "; ".join(items))
    if any(str(s.get("id") or "").startswith("dvids:") or "dvidshub" in str(s.get("url") or "")
           for s in job.get("sources") or []):
        lines.append(DOD_NOTE)
    return "\n".join(lines)


def chapters_len_est(job: dict) -> int:
    """Độ dài ước của khối mốc chương (tiêu đề + 1 dòng "M:SS Tên" mỗi chương, dư 2 ký tự/dòng)."""
    h = HEAD.get(job.get("language") or "en", HEAD["en"])["chapters"]
    return len(h) + sum(len(str(c.get("title") or "")) + 8 for c in job.get("chapters") or [])


def desc_len_est(desc: str, job: dict) -> int:
    """Độ dài mô tả sẽ đăng: còn [[CHAPTERS]] thì thay bằng độ dài ước của khối mốc chương."""
    d = desc or ""
    return len(d) - len(CHAPTERS_MARK) + chapters_len_est(job) if CHAPTERS_MARK in d else len(d)


# ================================================================ L13 bố cục đồ họa (Quản lý 24/12, D3: QA máy 100/100 mà
# thẻ chương 3 dòng bị vạch/chấm đè, cung bản đồ đè tiêu đề, vòng tròn cắt dòng phụ)
LAYOUT_TYPES = ("chapter", "flight", "geo", "cycle", "map", "stat", "table", "compare", "timeline", "layers", "quote")
# Font đo L13 (Quản lý 24/12: L13 báo 0 mà bản cloud đè chữ). Khuôn dùng 'Noto Sans' — cloud cài fonts-noto, máy này không có
# nên Chromium thay bằng Segoe UI, hẹp hơn ~5 %. Open Sans (bộ nét Latin mà Noto Sans dựng lại) đo khớp khung cloud trong ±2 %
# (a02: chữ to 921/919 px, nhãn 972/969, tiêu đề chương 1335/1324, ô bảng 240/238) → đứng thay 'Noto Sans', phóng 101,5 % cho
# chắc phía rộng. Tìm tệp: ACS_L13_FONT_DIR → fonts_l13/ cạnh studio → bản Open Sans có sẵn trong máy (S75Pro, Garena).
L13_FONT_FACES = (("OpenSans-Regular.ttf", "100 549"), ("OpenSans-Semibold.ttf", "550 649"),
                  ("OpenSans-Bold.ttf", "650 749"), ("OpenSans-ExtraBold.ttf", "750 1000"))
L13_FONT_DIRS = (config.ROOT / "fonts_l13", Path(r"C:\Program Files (x86)\S75Pro\font"),
                 Path(r"C:\Program Files (x86)\Garena\Garena\2.0.1909.2618\web\assets\fonts\opensans"))
L13_FONT_SCALE = 1.015


def l13_font_css() -> str | None:
    """CSS @font-face cho L13: '' nếu máy có Noto Sans thật (vd. cloud), CSS Open Sans đứng thay nếu không,
    None nếu không có cả hai (L13 đo bằng font khác cloud → báo đỏ, không tin số đo)."""
    import os

    noto = [Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "NotoSans-Regular.ttf",
            Path(os.environ.get("LOCALAPPDATA", ".")) / "Microsoft" / "Windows" / "Fonts" / "NotoSans-Regular.ttf",
            Path("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf")]
    if any(p.is_file() for p in noto):
        return ""
    dirs = ([Path(os.environ["ACS_L13_FONT_DIR"])] if os.environ.get("ACS_L13_FONT_DIR") else []) + list(L13_FONT_DIRS)
    out = []
    for name, w in L13_FONT_FACES:
        p = next((d / name for d in dirs if (d / name).is_file()), None)
        if p is None:
            return None
        out.append(f"@font-face {{ font-family: 'Noto Sans'; src: url('{p.resolve().as_uri()}'); font-weight: {w}; "
                   f"size-adjust: {L13_FONT_SCALE * 100:.1f}%; }}")
    return "\n".join(out)
LAYOUT_CACHE_DIR = config.ROOT / "output" / "long" / "_layout_cache"
LC_MARK_A = "// ---------------------------------------------------------------- kiểm bố cục"   # khối layoutCheck trong
LC_MARK_B = "window.renderAt = function (t) {"                                              # overlay_long.html


def khuon_luu(ov: Path | None = None) -> set[str]:
    """Giữ bản khuôn overlay theo md5 (output/long/_layout_cache/khuon_<md5>.html) để cổng L13 kiểm ĐÚNG khuôn đã dùng
    khi dựng, kể cả khi khuôn hiện tại đổi sau đó (vd. chỉ thêm luật kiểm). Giữ cả bản xuống dòng LF và CRLF (máy cloud
    có thể ra md5 khác). Trả tập md5 của khuôn hiện tại (mọi kiểu xuống dòng)."""
    from app import renderer_long as RL

    raw = Path(ov or RL.OVERLAY_PATH).read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    out = set()
    for v in (raw, lf, lf.replace(b"\n", b"\r\n")):
        m = hashlib.md5(v).hexdigest()
        out.add(m)
        f = LAYOUT_CACHE_DIR / f"khuon_{m}.html"
        if not f.is_file():
            try:
                LAYOUT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
                f.write_bytes(v)
            except OSError:
                pass
    return out


def khuon_kiem(md5: str) -> Path | None:
    """Bản khuôn đã dùng khi dựng (theo md5) ghép khối layoutCheck của khuôn HIỆN TẠI: kiểm đúng hình trong video bằng
    luật mới nhất. None nếu không còn giữ bản khuôn đó."""
    from app import renderer_long as RL

    f = LAYOUT_CACHE_DIR / f"khuon_{md5}.html"
    if not f.is_file():
        return None
    old = f.read_bytes().decode("utf-8")
    cur = RL.OVERLAY_PATH.read_bytes().decode("utf-8")
    a, b = cur.find(LC_MARK_A), cur.find(LC_MARK_B)
    if a < 0 or b < a or old.count(LC_MARK_B) != 1:
        return None
    blk = cur[a:b].replace("\r\n", "\n")
    if "\r\n" in old:
        blk = blk.replace("\n", "\r\n")
    oa, ob = old.find(LC_MARK_A), old.find(LC_MARK_B)
    new = old[:oa] + blk + old[ob:] if 0 <= oa < ob else old.replace(LC_MARK_B, blk + LC_MARK_B)
    out = LAYOUT_CACHE_DIR / f"kiem_{md5[:12]}_{hashlib.md5(blk.encode('utf-8')).hexdigest()[:8]}.html"
    if not out.is_file():
        out.write_bytes(new.encode("utf-8"))
    return out


def layout_check(job: dict, overlay: Path | None = None) -> list[str]:
    """Dựng thử lớp đồ họa bằng trình duyệt (KHÔNG cần video, không TTS): mỗi thẻ chương / sơ đồ flight, geo, cycle,
    map hiện ở trạng thái cuối (mọi nét đã vẽ), gọi window.layoutCheck() của overlay_long.html. Trả danh sách vi phạm:
    chữ tiêu đề chương chạm vạch/chấm, nét vẽ / vòng / biểu tượng / nhãn vào vùng tiêu đề. Có bộ đệm theo (nội dung
    cảnh + khuôn) trong output/long/_layout_cache/."""
    from app import renderer_long as RL

    ov = Path(overlay or RL.OVERLAY_PATH)
    flat = RL.flatten(job)
    sc: list[dict] = []
    t = 0.0
    for s in flat:
        if s["type"] not in LAYOUT_TYPES:
            continue
        sc.append({"idx": s["idx"], "type": s["type"], "t0": round(t, 3), "dur": 30.0, "chapter_no": s["chapter_no"],
                   "chapter_title": s["chapter_title"], "label": "", "data": s.get("data") or {}, "caps": [],
                   "source_clip": "", "clip_offset": None, "source": "", "reveal": None, "card": None,
                   "missing": False, "note": "", **RL.overlay_fields(s)})
        t += 30.0
    if not sc:
        return []
    # câu miễn trừ (kênh A/B) hiện ở cảnh mở video: kiểm cùng cảnh 0 (a02/b02: câu miễn trừ đè dòng nguồn)
    disc = RL._disclaimer(job) if sc[0]["idx"] == 0 else None
    payload = {"accent": job.get("accent_color") or "#ffcc00", "lang": job.get("language") or "", "draft": False,
               "sample": False, "chapter_count": len(job.get("chapters") or []), "scenes": sc,
               "disclaimer": {**disc, "until": 29.5} if disc else None, "center": bool(job.get("can_giua"))}
    css = l13_font_css()
    if css is None:
        return ["máy kiểm thiếu font giống cloud (Noto Sans / Open Sans trong fonts_l13/) — L13 đo bằng font khác, "
                "không tin được: chép Open Sans vào fonts_l13/ rồi kiểm lại"]
    key = hashlib.sha1((json.dumps(payload, ensure_ascii=False, sort_keys=True) + hashlib.md5(ov.read_bytes()).hexdigest()
                        + css).encode("utf-8")).hexdigest()[:20]
    cf = LAYOUT_CACHE_DIR / f"{job.get('id') or 'job'}_{hashlib.md5(ov.read_bytes()).hexdigest()[:8]}.json"
    try:
        c = json.loads(cf.read_text(encoding="utf-8"))
        if c.get("key") == key:
            return list(c.get("out") or [])
    except (OSError, ValueError):
        pass
    from playwright.sync_api import sync_playwright

    from app.motion_renderer import _find_browser_exe

    out: list[str] = []
    with sync_playwright() as p:
        kw: dict = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage", "--allow-file-access-from-files"]}
        exe = _find_browser_exe()
        if exe:
            kw["executable_path"] = exe
        br = p.chromium.launch(**kw)
        try:
            page = br.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
            page.goto(ov.resolve().as_uri(), wait_until="load")
            if not page.evaluate("() => typeof window.layoutCheck === 'function'"):
                raise PipelineError(f"{ov.name} chưa có layoutCheck (khuôn cũ)")
            if css:
                page.add_style_tag(content=css)
            # nạp hết mặt chữ trước khi dựng cảnh: khuôn đo chữ lúc dựng (tự co), font chưa nạp thì đo sai
            page.evaluate("() => Promise.all([...document.fonts].map(f => f.load().catch(() => null))).then(() => true)")
            page.evaluate("d => window.initLong(d)", payload)
            page.evaluate("() => document.fonts.ready.then(() => true)")
            for s in sc:
                page.evaluate("t => window.renderAt(t)", s["t0"] + 29.0)
                for x in page.evaluate("() => window.layoutCheck()") or []:
                    out.append(f"chương {s['chapter_no']}, cảnh #{s['idx']} ({s['type']}): {x}")
        finally:
            br.close()
    try:
        LAYOUT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cf.write_text(json.dumps({"key": key, "out": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass
    return out


def compose_description(job: dict) -> str:
    """Mô tả = mở bài + [[CHAPTERS]] (thay bằng mốc thật sau khi dựng) + khối nguồn. #Shorts bị bỏ.
    Mục "Data:" gộp trùng với danh sách nguồn có sẵn trong mở bài. Ước vượt DESC_BUILD_MAX → gộp clip DVIDS không ghi
    công thành 1 dòng (vẫn đủ mã)."""
    intro = _SHORTS.sub("", job.get("description_intro") or "").strip()
    if CHAPTERS_MARK not in intro:
        intro = f"{intro}\n\n{CHAPTERS_MARK}".strip()
    ctx = intro.replace(SOURCES_MARK, "")

    def put(src: str) -> str:
        return (intro.replace(SOURCES_MARK, src) if SOURCES_MARK in intro else f"{intro}\n\n{src}").strip()

    d = put(sources_block(job, ctx))
    if desc_len_est(d, job) > DESC_BUILD_MAX:
        d = put(sources_block(job, ctx, compact=True))
    return d


def chapter_block(job: dict, chapters_txt: str) -> str:
    h = HEAD.get(job.get("language") or "en", HEAD["en"])
    return f"{h['chapters']}\n{chapters_txt.strip()}"


def fill_chapters(description: str, job: dict, chapters_txt: str) -> str | None:
    """Đặt mốc chương thật vào mô tả: thay [[CHAPTERS]], hoặc thay khối mốc cũ ngay sau tiêu đề chương (dựng lại).
    None = mô tả không có chỗ đặt (web đã xóa dấu) → không sửa, cổng sẽ báo."""
    block = chapter_block(job, chapters_txt)
    if CHAPTERS_MARK in description:
        return description.replace(CHAPTERS_MARK, block)
    head = HEAD.get(job.get("language") or "en", HEAD["en"])["chapters"]
    lines = description.splitlines()
    for i, ln in enumerate(lines):
        if ln.strip() == head:
            j = i + 1
            while j < len(lines) and _TS_LINE.match(lines[j]):
                j += 1
            return "\n".join(lines[:i] + block.splitlines() + lines[j:])
    return None


def chapter_lines(description: str) -> list[str]:
    return [ln.strip() for ln in (description or "").splitlines() if _TS_LINE.match(ln)]


# ================================================================ kiểm file wave (trước build)
def _cue_missing(narration: str, cue: str) -> bool:
    from app import renderer_long as RL

    words = [{"w": w, "t0": float(i), "t1": float(i)} for i, w in enumerate(str(narration or "").split())]
    return bool(str(cue or "").strip()) and RL.cue_time(words, cue) is None


# Mức khuôn overlay_long.html vẽ (các .slice(0, N) khi dựng cảnh): dữ liệu dài hơn bị CẮT IM LẶNG — b05 #45 stat 4 ô «4 MÓN» chỉ hiện
# 3, QA máy 100/100 (Quản lý 25/12) → build ĐỎ + cổng L13 ĐỎ. Đổi khuôn thì đổi bảng này cho khớp.
KHUON_CAT: dict[str, tuple[tuple[str, int, str], ...]] = {
    "stat": (("rows", 3, "ô số"),),
    "compare": (("items", 5, "thanh"),),
    "timeline": (("items", 6, "mốc"),),
    "layers": (("layers", 5, "lớp"),),
    "table": (("columns", 4, "cột"), ("rows", 6, "dòng")),
    "map": (("zones", 16, "khu"), ("points", 24, "điểm"), ("arrows", 4, "mũi tên"), ("side", 4, "dòng cột chú thích")),
    "flight": (("nodes", 8, "nút"), ("paths", 6, "đường bay")),
    "geo": (("places", 12, "địa danh"), ("links", 6, "đường nối"), ("rings", 3, "vòng tầm")),
    "cycle": (("phases", 5, "pha"),),
}
# nhóm cảnh map nối liền (renderer_long.link_scenes) dùng CHUNG một bố cục gộp mọi điểm / mũi tên của nhóm: khuôn vẽ 32 / 4 đầu
KHUON_CAT_MAP_NHOM = (("points", 32, "điểm"), ("arrows", 4, "mũi tên"))


def khuon_cat(chapters: list) -> list[str]:
    """Cảnh có dữ liệu dài hơn mức khuôn vẽ (KHUON_CAT, KHUON_CAT_MAP_NHOM): khuôn cắt im lặng phần dư → ĐỎ. Số cảnh #idx như lúc
    dựng (renderer_long.flatten, tính cả thẻ chương). Dùng chung build (validate) và cổng (L13_layout)."""
    from app import renderer_long as RL

    try:
        flat = RL.flatten({"chapters": chapters or []})
    except Exception:  # noqa: BLE001 — loại cảnh lạ: validate đã báo
        return []
    out: list[str] = []
    for s in flat:
        d = s.get("data") or {}
        for key, n, what in KHUON_CAT.get(s["type"], ()):
            v = d.get(key) or []
            if isinstance(v, list) and len(v) > n:
                out.append(f"cảnh #{s['idx']} (chương {s['chapter_no']}) {s['type']}: {len(v)} {what} ({key}) > {n} — khuôn chỉ vẽ "
                           f"{n} đầu, phần dư bị cắt im lặng; bớt hoặc tách cảnh")
    links = RL.full_links(flat)
    seen: set[int] = set()
    for s in flat:
        lay = (links.get(s["idx"]) or {}).get("map_layout")
        if s["type"] != "map" or not lay or id(lay) in seen:
            continue
        seen.add(id(lay))
        grp = [x["idx"] for x in flat if (links.get(x["idx"]) or {}).get("map_layout") is lay]
        for key, n, what in KHUON_CAT_MAP_NHOM:
            if len(lay.get(key) or []) > n:
                out.append(f"nhóm cảnh map nối liền #{grp[0]}–#{grp[-1]}: gộp {len(lay[key])} {what} khác nhau > {n} — khuôn chỉ vẽ "
                           f"{n} đầu (bố cục chung cả nhóm), phần dư bị cắt im lặng; bớt {what} hoặc tách nhóm (đổi tiêu đề / khu)")
    return out


def _check_graphic(t: str, s: dict, q: str, errors: list[str], warns: list[str]) -> None:
    """Kiểm dữ liệu của một cảnh đồ họa (stat/compare/quote/timeline/layers/table/map/flight/geo/cycle)."""
    from app import renderer_long as RL

    d = s.get("data") or {}
    nar = str(s.get("narration") or "")
    if not str(d.get("source") or "").strip():
        errors.append(f"{q} {t} thiếu data.source")
    bad = sorted({m for m in re.findall(r"\[\[([a-z]+)\]\]", json.dumps(d, ensure_ascii=False)) if m not in RL.MAP_KINDS})
    if bad:
        warns.append(f"{q} mã biểu tượng lạ {', '.join('[[' + b + ']]' for b in bad)} — hiện nguyên chữ "
                     f"(có: {', '.join(RL.MAP_KINDS)})")
    if t == "stat" and not str(d.get("big") or "").strip():
        errors.append(f"{q} stat thiếu data.big")
    elif t == "compare" and not (2 <= len(d.get("items") or []) <= 5):
        errors.append(f"{q} compare cần 2–5 items")
    elif t == "quote":
        txt = str(d.get("text") or "").strip()
        if not txt:
            errors.append(f"{q} quote thiếu data.text")
        elif len(txt) > RULES["quote_max_chars"]:
            errors.append(f"{q} quote dài {len(txt)} ký tự > {RULES['quote_max_chars']}")
        if not str(d.get("who") or "").strip():
            errors.append(f"{q} quote thiếu data.who (người nói)")
    elif t == "timeline":
        items = d.get("items") or []
        if not 2 <= len(items) <= 6:
            errors.append(f"{q} timeline cần 2–6 items")
        for k, x in enumerate(items, 1):
            if not isinstance(x, dict) or not str(x.get("when") or "").strip() or not str(x.get("text") or "").strip():
                errors.append(f"{q} timeline mốc {k} thiếu when/text")
                continue
            if len(str(x["text"])) > 60:
                warns.append(f"{q} timeline mốc {k}: chữ {len(str(x['text']))} ký tự (> 60 dễ thành 4 dòng)")
            if _cue_missing(nar, x.get("cue")):
                warns.append(f"{q} timeline mốc {k}: cue {x['cue']!r} không có trong lời — sẽ hiện theo nhịp đều")
        f = d.get("focus")
        if f not in (None, 0, "") and not (isinstance(f, int) and 1 <= f <= len(items)):
            errors.append(f"{q} timeline focus {f!r} phải là số mốc 1–{len(items)}")
    elif t == "layers":
        lay = d.get("layers") or []
        if not 2 <= len(lay) <= 5:
            errors.append(f"{q} layers cần 2–5 lớp")
        names = [str((x.get("name") if isinstance(x, dict) else x) or "").strip() for x in lay]
        if any(not n for n in names):
            errors.append(f"{q} layers có lớp thiếu name")
        for n in names:
            if len(n) > 10:
                warns.append(f"{q} layers tên lớp {n!r} dài {len(n)} ký tự (> 10 có thể tràn vòng)")
        on = d.get("on")
        ok = on in (None, 0, "", "all") or (isinstance(on, int) and 1 <= on <= len(lay)) or (
            isinstance(on, list) and on and all(isinstance(x, int) and 1 <= x <= len(lay) for x in on))
        if not ok:
            errors.append(f"{q} layers on {on!r} phải là số lớp 1–{len(lay)}, danh sách số, hoặc \"all\"")
    elif t == "table":
        cols = d.get("columns") or []
        rows = d.get("rows") or []
        if not 2 <= len(cols) <= 4:
            errors.append(f"{q} table cần 2–4 columns")
        if not 1 <= len(rows) <= 6:
            errors.append(f"{q} table cần 1–6 rows")
        for k, r in enumerate(rows, 1):       # ảnh nhỏ đầu hàng (rows[].img): tệp trong dự án + ghi nguồn
            im = str(r.get("img") or "").strip() if isinstance(r, dict) else ""
            if im and not (config.ROOT / im).is_file():
                errors.append(f"{q} table dòng {k}: ảnh {im} không có trong dự án")
        if any(isinstance(r, dict) and str(r.get("img") or "").strip() for r in rows) and not str(d.get("img_credit") or "").strip():
            errors.append(f"{q} table có ảnh đầu hàng (rows[].img) nhưng thiếu img_credit (ghi nguồn ảnh)")
        for k, r in enumerate(rows, 1):
            cells = r if isinstance(r, list) else (r.get("cells") if isinstance(r, dict) else None)
            if not isinstance(cells, list) or len(cells) != len(cols):
                errors.append(f"{q} table dòng {k}: cần đúng {len(cols)} ô")
                continue
            for c in cells:
                if len(str(c)) > 44:
                    warns.append(f"{q} table dòng {k}: ô {str(c)[:24]!r}… dài {len(str(c))} ký tự (> 44)")
            cues = d.get("cues") or []
            cue = r.get("cue") if isinstance(r, dict) else (cues[k - 1] if k <= len(cues) else None)
            if _cue_missing(nar, cue):
                warns.append(f"{q} table dòng {k}: cue {cue!r} không có trong lời — sẽ hiện theo nhịp đều")
        if str(d.get("reveal") or "all").lower() not in ("all", "step", "cue"):
            errors.append(f"{q} table reveal {d.get('reveal')!r} phải là all / step / cue")
        if d.get("upto") is not None and not (isinstance(d["upto"], int) and 1 <= d["upto"] <= len(rows)):
            errors.append(f"{q} table upto {d['upto']!r} phải là 1–{len(rows)}")
    elif t == "map":
        _check_map(d, nar, q, errors, warns)
    elif t in RL.DIAGRAM_TYPES:
        _check_diagram(t, d, nar, q, errors, warns)


_MAP_POS = (None, "", "right", "left", "up", "down", "ru", "rd", "lu", "ld")


def _num(v: Any) -> float | None:
    if isinstance(v, bool):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _check_diagram(t: str, d: dict, nar: str, q: str, errors: list[str], warns: list[str]) -> None:
    """Sơ đồ vẽ flight / geo / cycle (renderer_long.DIAGRAM_TYPES): biểu tượng, màu, kiểu đường, tọa độ, cue."""
    from app import renderer_long as RL

    def tone_ok(v: Any) -> bool:
        return v in (None, "") or v in RL.DIAGRAM_TONES or bool(re.fullmatch(r"#[0-9a-fA-F]{6}", str(v)))

    def cue_warn(what: str, x: Any) -> None:
        if isinstance(x, dict) and _cue_missing(nar, x.get("cue")):
            warns.append(f"{q} {t} {what}: cue {x['cue']!r} không có trong lời — sẽ hiện theo nhịp đều")

    def label_warn(what: str, s: Any, n: int) -> None:
        if len(str(s or "")) > n:
            warns.append(f"{q} {t} {what}: chữ {str(s)[:24]!r}… dài {len(str(s))} ký tự (> {n})")

    def in100(v: Any) -> bool:
        x = _num(v)
        return x is not None and 0 <= x <= 100

    if str(d.get("reveal") or "") not in ("", "all", "step", "cue"):
        errors.append(f"{q} {t} reveal {d.get('reveal')!r} phải là all / step / cue")
    if t == "flight":
        nodes, paths = d.get("nodes") or [], d.get("paths") or []
        if not 1 <= len(nodes) <= 8:
            errors.append(f"{q} flight cần 1–8 nodes")
        if len(paths) > 6:
            errors.append(f"{q} flight {len(paths)} paths > 6")
        if not paths and len(nodes) < 2:
            errors.append(f"{q} flight cần ít nhất một path hoặc hai nodes")
        for key in ("ground", "sea"):
            if d.get(key) not in (None, "") and not in100(d.get(key)):
                errors.append(f"{q} flight {key} phải là số 0–100 (độ cao mặt đất / mặt biển trong khung)")
        ids = set()
        for k, n in enumerate(nodes, 1):
            if not isinstance(n, dict):
                errors.append(f"{q} flight node {k} phải là object {{id, kind, label, x, y}}")
                continue
            nid = str(n.get("id") if n.get("id") is not None else k)
            if nid in ids:
                errors.append(f"{q} flight node {k}: id {nid!r} trùng")
            ids.add(nid)
            if n.get("kind") not in RL.DIAGRAM_KINDS:
                errors.append(f"{q} flight node {k}: kind {n.get('kind')!r} phải là một trong {', '.join(RL.DIAGRAM_KINDS)}")
            if not in100(n.get("x")):
                errors.append(f"{q} flight node {k}: x phải là số 0–100")
            y = n.get("y")
            if y in ("ground", "sea"):
                if d.get(y) in (None, ""):
                    errors.append(f"{q} flight node {k}: y {y!r} cần data.{y}")
            elif not in100(y):
                errors.append(f"{q} flight node {k}: y phải là số 0–100, \"ground\" hoặc \"sea\"")
            if n.get("pos") not in _MAP_POS:
                errors.append(f"{q} flight node {k}: pos {n.get('pos')!r} phải là right/left/up/down/ru/rd/lu/ld")
            label_warn(f"node {k}", n.get("label"), 24)
            cue_warn(f"node {k}", n)
        for k, p in enumerate(paths, 1):
            if not isinstance(p, dict):
                errors.append(f"{q} flight path {k} phải là object {{from, to, shape, label}}")
                continue
            for end in ("from", "to"):
                v = p.get(end)
                ok = (isinstance(v, list) and len(v) == 2 and all(in100(c) for c in v)) or (
                    not isinstance(v, (list, dict, bool)) and v is not None and str(v) in ids)
                if not ok:
                    errors.append(f"{q} flight path {k}: {end} {v!r} phải là id một node hoặc [x, y] (0–100)")
            if str(p.get("shape") or "straight") not in RL.FLIGHT_SHAPES:
                errors.append(f"{q} flight path {k}: shape {p.get('shape')!r} phải là {', '.join(RL.FLIGHT_SHAPES)}")
            if not tone_ok(p.get("tone")):
                errors.append(f"{q} flight path {k}: tone {p.get('tone')!r} phải là {', '.join(RL.DIAGRAM_TONES)} hoặc #rrggbb")
            if p.get("lift") not in (None, "") and not (_num(p.get("lift")) is not None and 5 <= _num(p.get("lift")) <= 100):
                errors.append(f"{q} flight path {k}: lift phải là 5–100 (% chiều cao khung)")
            if p.get("pos") not in _MAP_POS:
                errors.append(f"{q} flight path {k}: pos {p.get('pos')!r} phải là right/left/up/down/ru/rd/lu/ld")
            label_warn(f"path {k}", p.get("label"), 26)
            cue_warn(f"path {k}", p)
    elif t == "geo":
        base = str(d.get("base") or "us").lower()
        if base not in RL.GEO_BASES:
            errors.append(f"{q} geo base {d.get('base')!r} phải là {' / '.join(RL.GEO_BASES)}")
            return
        places, links, rings = d.get("places") or [], d.get("links") or [], d.get("rings") or []
        if not 1 <= len(places) <= 12:
            errors.append(f"{q} geo cần 1–12 places")
        if len(links) > 6 or len(rings) > 3:
            errors.append(f"{q} geo tối đa 6 links, 3 rings")
        names = set()

        def where_ok(o: Any) -> bool:
            if base == "us":
                la, lo = (_num(o[0]), _num(o[1])) if isinstance(o, list) and len(o) == 2 else (
                    (_num(o.get("lat")), _num(o.get("lon"))) if isinstance(o, dict) else (None, None))
                return la is not None and lo is not None and 24.0 <= la <= 49.5 and -125.0 <= lo <= -66.5
            if isinstance(o, list):
                return len(o) == 2 and all(in100(c) for c in o)
            return isinstance(o, dict) and in100(o.get("x")) and in100(o.get("y"))

        where = "lat 24–49,5 / lon −125…−66,5 (48 bang liền kề)" if base == "us" else "x, y 0–100"
        for k, p in enumerate(places, 1):
            if not isinstance(p, dict) or not str(p.get("name") or "").strip():
                errors.append(f"{q} geo place {k} thiếu name")
                continue
            names.add(str(p["name"]))
            if p.get("id") is not None:
                names.add(str(p["id"]))
            if not where_ok(p):
                errors.append(f"{q} geo place {k} ({p['name']}): cần {where}")
            if p.get("kind") not in (None, "") and p.get("kind") not in RL.DIAGRAM_KINDS:
                errors.append(f"{q} geo place {k}: kind {p.get('kind')!r} phải là một trong {', '.join(RL.DIAGRAM_KINDS)}")
            if p.get("pos") not in _MAP_POS:
                errors.append(f"{q} geo place {k}: pos {p.get('pos')!r} phải là right/left/up/down/ru/rd/lu/ld")
            label_warn(f"place {k}", p["name"], 22)
            label_warn(f"place {k} sub", p.get("sub"), 26)
            cue_warn(f"place {k}", p)

        def ref_ok(v: Any) -> bool:
            return where_ok(v) if isinstance(v, list) else (v is not None and str(v) in names)

        for k, ln in enumerate(links, 1):
            if not isinstance(ln, dict) or not ref_ok(ln.get("from")) or not ref_ok(ln.get("to")):
                errors.append(f"{q} geo link {k}: from/to phải là tên một place hoặc tọa độ ({where})")
                continue
            if not tone_ok(ln.get("tone")):
                errors.append(f"{q} geo link {k}: tone {ln.get('tone')!r} lạ")
            label_warn(f"link {k}", ln.get("label"), 26)
            cue_warn(f"link {k}", ln)
        for k, r in enumerate(rings, 1):
            if not isinstance(r, dict) or not ref_ok(r.get("at")):
                errors.append(f"{q} geo ring {k}: at phải là tên một place hoặc tọa độ ({where})")
                continue
            if base == "us" and not (_num(r.get("miles")) or 0) > 0:
                errors.append(f"{q} geo ring {k}: base us cần miles > 0")
            if base == "none" and not (_num(r.get("r")) is not None and 2 <= _num(r.get("r")) <= 60):
                errors.append(f"{q} geo ring {k}: base none cần r 2–60 (% chiều cao khung)")
            if r.get("orbit") not in (None, "") and r.get("orbit") not in RL.DIAGRAM_KINDS:
                errors.append(f"{q} geo ring {k}: orbit {r.get('orbit')!r} phải là một trong {', '.join(RL.DIAGRAM_KINDS)}")
            if not tone_ok(r.get("tone")):
                errors.append(f"{q} geo ring {k}: tone {r.get('tone')!r} lạ")
            label_warn(f"ring {k}", r.get("label"), 26)
            label_warn(f"ring {k} note", r.get("note"), 34)
            cue_warn(f"ring {k}", r)
        if d.get("bg") and not str(d.get("bg_credit") or "").strip():
            errors.append(f"{q} geo có bg nhưng thiếu bg_credit (ảnh nền phải là phạm vi công cộng, ghi nguồn)")
    elif t == "cycle":
        ph = d.get("phases") or []
        if not 2 <= len(ph) <= 5:
            errors.append(f"{q} cycle cần 2–5 phases")
        for k, p in enumerate(ph, 1):
            if not isinstance(p, dict) or not str(p.get("name") or "").strip():
                errors.append(f"{q} cycle phase {k} thiếu name")
                continue
            if not (_num(p.get("value")) or 0) > 0:
                errors.append(f"{q} cycle phase {k}: value phải là số > 0 (độ dài đoạn tỷ lệ theo số)")
            if not tone_ok(p.get("tone")):
                errors.append(f"{q} cycle phase {k}: tone {p.get('tone')!r} lạ")
            label_warn(f"phase {k}", p.get("name"), 18)
            cue_warn(f"phase {k}", p)
        rep = d.get("repeat")
        if rep not in (None, "") and not (isinstance(rep, int) and not isinstance(rep, bool) and 1 <= rep <= 4):
            errors.append(f"{q} cycle repeat {rep!r} phải là 1–4")
        alt = d.get("alternate")
        if alt not in (None, ""):
            items = alt.get("items") if isinstance(alt, dict) else None
            if not isinstance(items, list) or not 1 <= len(items) <= 4:
                errors.append(f"{q} cycle alternate cần items 1–4 [{{name, color}}]")
            else:
                for k, x in enumerate(items, 1):
                    if not isinstance(x, dict) or not str(x.get("name") or "").strip():
                        errors.append(f"{q} cycle alternate item {k} thiếu name")
                    elif not tone_ok(x.get("color") or x.get("tone")):
                        errors.append(f"{q} cycle alternate item {k}: color {x.get('color')!r} lạ")
                on = alt.get("on")
                if on not in (None, "") and not (isinstance(on, int) and 1 <= on <= max(1, len(ph))):
                    errors.append(f"{q} cycle alternate on {on!r} phải là số phase 1–{len(ph)}")
                cue_warn("alternate", alt)


def _map_xy(o: Any) -> bool:
    if not isinstance(o, dict) or isinstance(o.get("x"), bool) or isinstance(o.get("y"), bool):
        return False
    try:
        x, y = float(o.get("x")), float(o.get("y"))
    except (TypeError, ValueError):
        return False
    return 0 <= x <= 100 and 0 <= y <= 100


def _check_map(d: dict, nar: str, q: str, errors: list[str], warns: list[str]) -> None:
    """Sơ đồ tự vẽ: khu/điểm/mũi tên theo tọa độ 0–100, loại điểm cố định (RL.MAP_KINDS)."""
    from app import renderer_long as RL

    zones, pts = d.get("zones") or [], d.get("points") or []
    if not zones and not pts:
        errors.append(f"{q} map cần ít nhất một khu (zones) hoặc một điểm (points)")
    if len(zones) > RULES["map_max_zones"]:
        errors.append(f"{q} map {len(zones)} khu > {RULES['map_max_zones']}")
    if len(pts) > RULES["map_max_points"]:
        errors.append(f"{q} map {len(pts)} điểm > {RULES['map_max_points']}")
    names = set()
    for k, z in enumerate(zones, 1):
        if not isinstance(z, dict) or not str(z.get("name") or "").strip():
            errors.append(f"{q} map khu {k} thiếu name")
            continue
        names.add(str(z["name"]))
        if not _map_xy(z):
            errors.append(f"{q} map khu {k} ({z['name']}): x, y phải là số 0–100")
        if len(str(z["name"])) > RULES["map_zone_chars"]:
            warns.append(f"{q} map khu {z['name']!r} dài {len(str(z['name']))} ký tự (> {RULES['map_zone_chars']})")
        if z.get("pos") not in _MAP_POS:
            errors.append(f"{q} map khu {k}: pos {z.get('pos')!r} phải là right/left/up/down/ru/rd/lu/ld")
    seen = set()
    for k, p in enumerate(pts, 1):
        if not isinstance(p, dict):
            errors.append(f"{q} map điểm {k} phải là object {{kind, label, x, y}}")
            continue
        if p.get("kind") not in RL.MAP_KINDS:
            errors.append(f"{q} map điểm {k}: kind {p.get('kind')!r} phải là một trong {', '.join(RL.MAP_KINDS)}")
        if not _map_xy(p):
            errors.append(f"{q} map điểm {k}: x, y phải là số 0–100")
        elif RL._map_key(p) in seen:
            warns.append(f"{q} map điểm {k} trùng hệt một điểm trước (cùng loại, tọa độ, nhãn)")
        else:
            seen.add(RL._map_key(p))
        if len(str(p.get("label") or "")) > RULES["map_label_chars"]:
            warns.append(f"{q} map nhãn điểm {k} {p['label']!r} dài {len(str(p['label']))} ký tự (> {RULES['map_label_chars']})")
        if p.get("pos") not in _MAP_POS:
            errors.append(f"{q} map điểm {k}: pos {p.get('pos')!r} phải là right/left/up/down/ru/rd/lu/ld")
        if _cue_missing(nar, p.get("cue")):
            warns.append(f"{q} map điểm {k}: cue {p['cue']!r} không có trong lời — sẽ hiện theo nhịp đều")

    def on_ok(v: Any) -> bool:
        if isinstance(v, bool):
            return False
        if isinstance(v, int):
            return 1 <= v <= len(pts)
        return isinstance(v, str) and (v == "all" or v in RL.MAP_KINDS or v in names)

    on = d.get("on")
    if on not in (None, "", 0) and not (all(on_ok(v) for v in on) if isinstance(on, list) and on else on_ok(on)):
        errors.append(f"{q} map on {on!r}: số điểm 1–{len(pts)}, tên loại, tên khu, \"all\" hoặc danh sách các thứ đó")
    arrows = d.get("arrows") or []
    if len(arrows) > 4:
        errors.append(f"{q} map {len(arrows)} mũi tên > 4")

    def xy(v: Any) -> bool:
        return isinstance(v, list) and len(v) == 2 and all(
            isinstance(c, (int, float)) and not isinstance(c, bool) and 0 <= c <= 100 for c in v)

    for k, a in enumerate(arrows, 1):
        if not isinstance(a, dict) or not xy(a.get("from")) or not xy(a.get("to")):
            errors.append(f"{q} map mũi tên {k}: from/to phải là [x, y] (0–100)")
            continue
        if a.get("text_at") is not None and not xy(a.get("text_at")):
            errors.append(f"{q} map mũi tên {k}: text_at phải là [x, y] (0–100)")
        if len(str(a.get("text") or "")) > 32:
            warns.append(f"{q} map chữ mũi tên {k} dài {len(str(a['text']))} ký tự (> 32)")
    side = d.get("side") or []
    if len(side) > 4:
        errors.append(f"{q} map side {len(side)} dòng > 4")
    for k, x in enumerate(side, 1):
        if not isinstance(x, dict) or x.get("kind") not in RL.MAP_KINDS or not str(x.get("text") or "").strip():
            errors.append(f"{q} map side dòng {k} cần kind (một trong {', '.join(RL.MAP_KINDS)}) và text")
        elif len(str(x["text"])) > 60:
            warns.append(f"{q} map side dòng {k} dài {len(str(x['text']))} ký tự (> 60)")
    asp = d.get("aspect")
    if asp is not None and not (isinstance(asp, (int, float)) and not isinstance(asp, bool) and 1.0 <= asp <= 2.2):
        errors.append(f"{q} map aspect {asp!r} phải là số 1.0–2.2")
    lg = d.get("legend")
    if lg is not None and not (isinstance(lg, dict) and all(k in RL.MAP_KINDS for k in lg)):
        errors.append(f"{q} map legend phải là {{loại: tên hiện}} với loại trong {', '.join(RL.MAP_KINDS)}")
    bg = str(d.get("bg") or "").strip()
    if bg:
        if not (RL._root() / bg).is_file():
            errors.append(f"{q} map ảnh nền {bg} không có trong dự án")
        if not str(d.get("bg_credit") or "").strip():
            errors.append(f"{q} map có ảnh nền (bg) thì phải ghi bg_credit (nguồn ảnh, vào mô tả)")


def _check_caption(s: dict, q: str, errors: list[str], warns: list[str]) -> None:
    c = caption_of(s)
    if not c:
        return
    txt, sub_ = str(c.get("text") or "").strip(), str(c.get("sub") or "").strip()
    if not txt:
        errors.append(f"{q} caption thiếu text")
    if len(txt) > 22:
        warns.append(f"{q} caption {txt[:20]!r}… dài {len(txt)} ký tự (> 22 chữ lớn dễ chạm giữa khung)")
    if len(sub_) > 60:
        warns.append(f"{q} caption sub dài {len(sub_)} ký tự (> 60)")
    if re.search(r"\d", txt + sub_) and not str(c.get("source") or "").strip():
        errors.append(f"{q} caption có số ({txt or sub_}) mà thiếu caption.source")
    if _cue_missing(s.get("narration") or "", c.get("cue")):
        warns.append(f"{q} caption cue {c['cue']!r} không có trong lời — hiện lúc 0,5 s")


def validate(data: dict, videos: list[dict], stats: dict | None = None) -> tuple[list[str], list[str]]:
    """(lỗi, cảnh báo) của file wave. stats (nếu đưa) nhận ước tính từng video: phút, số cảnh, phần tự làm, cảnh THIẾU."""
    from app import media_check
    from app import renderer_long as RL

    errors: list[str] = []
    warns: list[str] = []
    ids = [v.get("id") for v in data["videos"]]
    for d in {i for i in ids if ids.count(i) > 1}:
        errors.append(f"id trùng trong wave: {d}")
    for v in videos:
        vid = str(v.get("id") or "")
        p = f"[{vid or '?'}]"
        if not vid.startswith(ID_PREFIX):
            errors.append(f"{p} id video ngang phải bắt đầu bằng {ID_PREFIX!r}")
        try:
            ch = channel(v)
        except Exception as e:
            errors.append(f"{p} kênh không hợp lệ: {e}")
            continue
        for f in ("title", "description"):
            if not str(v.get(f) or "").strip() or "TODO" in str(v.get(f)):
                errors.append(f"{p} thiếu {f}")
        texts = [str(v.get("title") or ""), str(v.get("description") or "")] + [str(h) for h in v.get("hashtags") or []]
        if any(_SHORTS.search(t) or t.strip().lstrip("#").lower() == "shorts" for t in texts):
            errors.append(f"{p} video ngang không được gắn #Shorts")
        chs = v.get("chapters") or []
        if not chs:
            errors.append(f"{p} thiếu chapters")
        if len(chs) < RULES["chapters_min"]:
            warns.append(f"{p} {len(chs)} chương — YouTube chỉ hiện chương khi có ≥ {RULES['chapters_min']} mốc")
        n = 0
        n_missing = 0
        est_total = est_self = 0.0
        lang = str(v.get("language") or ch.language or "")
        rate = str(v.get("rate") or DEFAULT_RATE.get(lang, "+12%"))
        est_len = 0.0           # luật độ dài (VI theo âm tiết); est_total giữ cách ước cũ cho cửa sổ clip / phần tự làm
        clip_uses: dict[str, list[tuple[float, float]]] = {}
        for ci, c in enumerate(chs, 1):
            if not str(c.get("title") or "").strip():
                errors.append(f"{p} chương {ci} thiếu title")
            nen = str(c.get("nen") or "").strip()       # ảnh nền chương: tệp trong dự án + ghi nguồn
            if nen and not (config.ROOT / nen).is_file():
                errors.append(f"{p} chương {ci}: ảnh nền {nen} không có trong dự án")
            if nen and not str(c.get("nen_credit") or "").strip():
                warns.append(f"{p} chương {ci}: ảnh nền không có nen_credit — chỉ bỏ được khi ảnh do đội tự vẽ")
            for si, s in enumerate(c.get("scenes") or [], 1):
                q = f"{p} c{ci}.{si}"
                t = s.get("type", "clip")
                if t not in SCENE_TYPES:
                    errors.append(f"{q} loại cảnh lạ {t!r}")
                    continue
                n += 1
                words = len(str(s.get("narration") or "").split())
                if not words:
                    errors.append(f"{q} thiếu narration")
                est = max(RL.MIN_DUR.get(t, 3.0), 0.6 + words / 2.6)
                est_total += est
                est_len += len_est_scene(s, lang, rate)
                if t in SELF_MADE:
                    est_self += est
                    _check_graphic(t, s, q, errors, warns)
                    continue
                _check_caption(s, q, errors, warns)
                clip = s.get("source_clip")
                if is_missing(s):
                    n_missing += 1
                    warns.append(f"{q} THIẾU clip ({str(s.get('note') or '').strip()[:70] or 'missing'}) — build được, "
                                 f"render sẽ chặn tới khi có clip")
                    continue
                if not clip:
                    errors.append(f"{q} clip thiếu source_clip (chưa có clip thì ghi \"missing\": true hoặc note \"THIẾU…\")")
                    continue
                cp = _abs(clip)
                if not cp.exists():
                    errors.append(f"{q} thiếu file {clip}")
                    continue
                if not resolve_source(s):
                    errors.append(f"{q} {Path(clip).name}: không rõ nguồn (thêm source hoặc manifest pool)")
                if s.get("clip_offset") is None:
                    errors.append(f"{q} {Path(clip).name}: thiếu clip_offset")
                    continue
                off = float(s["clip_offset"])
                cdur = media_check.probe(cp)["dur"]
                try:                    # phóng/canh từng cảnh (zoom 1,0–1,5, anchor [x, y]); phóng chỉ với clip ≥ 1080p
                    zoom, _anchor = RL.framing(s)
                    pr = media_check.probe(cp)
                    if zoom > 1.0 and (pr["w"] < RL.ZOOM_MIN_W or pr["h"] < RL.ZOOM_MIN_H):
                        errors.append(f"{q} {cp.name}: phóng {zoom:g} cần clip ≥ {RL.ZOOM_MIN_W}x{RL.ZOOM_MIN_H} "
                                      f"(clip {pr['w']}x{pr['h']}, vỡ nét) — bỏ zoom hoặc đổi clip")
                except ValueError as e:
                    errors.append(f"{q} {cp.name}: {e}")
                if off + est > cdur + 0.05:
                    warns.append(f"{q} {cp.name}: đoạn ~{off:.1f}–{off + est:.1f}s vượt độ dài clip {cdur:.1f}s (sẽ lặp)")
                if ch.key in AB_KEYS and est > RULES["ab_clip_max_sec"]:
                    warns.append(f"{q} cảnh quay A/B ước ~{est:.1f}s > {RULES['ab_clip_max_sec']:.0f}s — rút lời hoặc tách cảnh")
                clip_uses.setdefault(str(clip), []).append((off, off + est))
        for clip, wins in clip_uses.items():
            wins.sort()
            for a, b in zip(wins, wins[1:]):
                if b[0] < a[1] - 0.5:
                    warns.append(f"{p} {Path(clip).name}: hai cảnh dùng đoạn chồng nhau {a[0]:.1f}s và {b[0]:.1f}s")
        if est_total:
            need = RULES["self_share_ab"] if ch.key in AB_KEYS else RULES["self_share"]
            if est_self / est_total < need:
                warns.append(f"{p} phần tự làm ước {est_self / est_total:.0%} < {need:.0%}")
            e2, w2 = len_est_flags(p, est_len, lang)
            errors += e2
            warns += w2
        if n and not (RULES["min_scenes"] <= n <= RULES["max_scenes"]):
            warns.append(f"{p} {n} cảnh (cần {RULES['min_scenes']}–{RULES['max_scenes']})")
        errors += [f"{p} {x}" for x in khuon_cat(chs)]          # dữ liệu dài hơn mức khuôn vẽ (Quản lý 25/12)
        for sid in v.get("short_spinoffs") or []:
            if not get_rec(sid):
                warns.append(f"{p} short_spinoffs: chưa có video {sid} trong DB")
        need = RULES["self_share_ab"] if ch.key in AB_KEYS else RULES["self_share"]
        if stats is not None:
            stats[vid] = {"est_sec": est_len, "est_words_sec": est_total, "scenes": n,
                          "self": est_self / est_total if est_total else 0.0,
                          "need": need, "missing": n_missing}
        # L10 xem trước (chỉ cảnh báo ở bước build; cổng mới chặn)
        try:
            tmp = {"id": vid, "channel_id": ch.id, "chapters": chs, "short_spinoffs": list(v.get("short_spinoffs") or [])}
            r10, y10, early = reuse_check(tmp, None, get_rec(vid))
            warns += [f"{p} L10 (sẽ ĐỎ ở cổng): {x}" for x in r10] + [f"{p} L10: {x}" for x in y10]
        except Exception as e:      # wave lỗi cấu trúc → lỗi khác đã báo
            warns.append(f"{p} L10 chưa kiểm được: {str(e)[:80]}")
    return errors, warns


# ================================================================ build
def build(wave_arg: str, only: list[str] | None = None, dry_run: bool = False, sync_meta: bool = False) -> list[dict]:
    from app.pipeline.common import register_video

    data = load_wave(wave_arg)
    wave = data["wave"]
    videos = select(data, only)
    stats: dict = {}
    errors, warns = validate(data, videos, stats)
    for w in warns:
        log(f"  cảnh báo: {w}")
    for e in errors:
        log(f"  LỖI: {e}")
    for vid, st in stats.items():
        miss = f", {st['missing']} cảnh THIẾU clip" if st["missing"] else ""
        tail = " — CÒN LỖI, chưa build" if errors else ""
        log(f"  [{vid}] ước ~{st['est_sec'] / 60:.1f} phút, {st['scenes']} cảnh, phần tự làm ~{st['self']:.0%} "
            f"(cần ≥ {st['need']:.0%}){miss}{tail}")
    if errors:
        raise PipelineError(f"File wave ngang có {len(errors)} lỗi — sửa {wave_file(wave_arg)} rồi chạy lại")
    built = [build_job(wave, v) for v in videos]
    too_long = []
    for job in built:       # mô tả sẽ đăng (DB nếu đã có dòng và không --sync-meta, không thì bản ghép mới) ≤ 4.900
        rec = get_rec(job["id"])
        desc = job["description"] if (rec is None or sync_meta) else (rec.get("description") or "")
        n = desc_len_est(desc, job)
        src = "bản ghép mới" if (rec is None or sync_meta) else "mô tả trong DB"
        log(f"  [{job['id']}] mô tả ~{n} ký tự ({src}, tính cả mốc chương ước; tối đa {DESC_BUILD_MAX})")
        if n > DESC_BUILD_MAX:
            too_long.append(f"{job['id']}: mô tả ~{n} ký tự > {DESC_BUILD_MAX} ({src}, tính cả mốc chương ước)")
    lay_bad = []
    for job in built:       # L13 bố cục đồ họa: kiểm TRƯỚC khi ghi job / dựng cloud (Quản lý 24/12)
        try:
            khuon_luu()     # giữ bản khuôn sắp dùng để dựng: cổng L13 sau này kiểm đúng khuôn này
            lb = layout_check(job)
        except Exception as e:      # máy không chạy được trình duyệt: chỉ báo, cổng L13 kiểm lại trước khi đăng
            log(f"  cảnh báo: [{job['id']}] chưa kiểm được bố cục đồ họa (L13): {type(e).__name__}: {str(e)[:120]}")
            continue
        log(f"  [{job['id']}] bố cục đồ họa (L13): {len(lb)} vi phạm")
        lay_bad += [f"{job['id']} L13: {x}" for x in lb]
    for x in too_long + lay_bad:
        log(f"  ĐỎ: {x}")
    if lay_bad and not too_long:
        raise PipelineError(f"{len(lay_bad)} vi phạm bố cục đồ họa (L13) — sửa toạ độ/nhãn trong wave rồi chạy lại; chưa ghi job nào")
    if too_long:
        raise PipelineError(f"{len(too_long)} bài mô tả quá dài — rút phần mở bài/Key facts trong wave (hoặc mô tả trên web) "
                            f"rồi chạy lại; chưa ghi job nào")
    jobs = []
    for v, job in zip(videos, built):
        path = job_path(job["id"])
        new = job_text(job)
        old = path.read_text(encoding="utf-8").rstrip("\n") if path.exists() else None
        if old == new:
            action = "không đổi"
        elif dry_run:
            action = "SẼ GHI" if old is None else "SẼ CẬP NHẬT"
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(new, encoding="utf-8")
            action = "đã ghi" if old is None else "đã cập nhật"
        rec = get_rec(job["id"])
        if dry_run:
            dba = "SẼ TẠO dòng DB (draft, horizontal_16x9)" if rec is None else f"DB đã có (status={rec.get('status')})"
        else:
            dba = "DB: " + register_video(wave, v, job, sync_meta=sync_meta)
            r2 = get_rec(job["id"]) or {}
            if (r2.get("tiktok_status") or "") in ("", "not_uploaded"):   # video ngang chỉ lên YouTube
                from app.pipeline.common import set_fields

                set_fields(job["id"], tiktok_status=TIKTOK_SKIP)
        n = len(flat_scenes(job))
        log(f"  [{job['id']}] {path.name}: {action} | {len(job['chapters'])} chương, {n} cảnh, "
            f"{len(job['sources'])} nguồn hình | {dba}")
        jobs.append(job)
    return jobs


def load_job(vid: str) -> dict:
    p = job_path(vid)
    if not p.exists():
        raise PipelineError(f"chưa có {p} — chạy build trước")
    return json.loads(p.read_text(encoding="utf-8"))


# ================================================================ dựng (tại máy; đoạn nào cũng ≤ ~12 phút)
def render(vid: str, segments: list[int] | None = None, all_: bool = False, assemble_only: bool = False,
           dry_run: bool = False, threads: int = 2, draft_job: dict | None = None, cloud: bool = False,
           wait_min: int = 90) -> dict:
    """Dựng video. draft_job (lệnh render --draft): dựng BẢN NHÁP thẳng từ file wave — không cần build, KHÔNG ghi
    DB, không ghi jobs/; cảnh THIẾU clip thành thẻ "CLIP THIẾU"; lỗi preflight chỉ in ra; ra <output>/long/<id>/draft/."""
    from app import renderer_long as R

    draft = draft_job is not None
    if draft:
        job = {**draft_job, "draft": True}
        for x in preflight(job):
            log(f"  [{vid}] (nháp, không chặn) {x}")
    else:
        job = load_job(vid)
        rec = get_rec(vid)
        if rec and (rec.get("status") or "") in ("approved", "published"):
            raise PipelineError(f"{vid} đang {rec.get('status')} — không dựng lại video đã duyệt/đã đăng")
        pre = preflight(job)
        if pre:
            for x in pre:
                log(f"  [{vid}] CHẶN: {x}")
            raise PipelineError(f"{vid}: CHƯA dựng được ({len(pre)} lỗi)")
    scenes = R.flatten(job)
    segs = R.plan_segments(scenes, float(job.get("segment_sec") or R.DEFAULT_SEGMENT_SEC))
    todo = list(range(len(segs))) if all_ else (segments or [])
    od = out_dir(vid) / "draft" if draft else out_dir(vid)
    if cloud:
        return render_cloud(vid, job, od, len(segs), draft=draft, dry_run=dry_run, wait_min=wait_min)
    if draft and all_:          # dựng tiếp: bỏ qua đoạn đã có (máy tắt giữa chừng / lỗi mạng giọng đọc)
        todo = [k for k in todo if not (od / f"{vid}_seg{k:02d}.json").exists()]
    if dry_run:
        log(f"  [{vid}] SẼ dựng đoạn {todo or '-'} / {len(segs)} đoạn vào {od}" + ("; rồi ghép" if all_ or assemble_only else ""))
        return {"video_id": vid, "dry_run": True, "segments": len(segs)}
    od.mkdir(parents=True, exist_ok=True)
    for k in todo:
        m = R.render_segment(job, k, od, threads=threads, sample=bool(job.get("sample")))
        log(f"  [{vid}] đoạn {k}: {m['duration']:.1f}s → {m['path']}")
    if not (all_ or assemble_only):
        return {"video_id": vid, "segments": len(segs), "done": todo}
    info = R.assemble(job, od, threads=threads)
    if draft:
        log(f"  [{vid}] BẢN NHÁP {info['duration'] / 60:.1f} phút → {info['path']} (không ghi DB)")
        return info
    _register_rendered(vid, job, info)
    return info


# ================================================================ dựng trên GitHub (cloud_render_long.yml)
LONG_WORKFLOW = "cloud_render_long.yml"
# lô đẩy dữ liệu dựng ngang: 8 MB/lần push (mạng chậm hay HTTP 408 với lô 50 MB); đổi bằng ACS_LONG_BATCH_MB
LONG_BATCH_BYTES = int(float(__import__("os").environ.get("ACS_LONG_BATCH_MB", "").strip() or 8) * 1e6)
# Code cloud cần (KHÔNG tự đẩy: Quản lý soát rồi đẩy). Khác bản trên repo → chặn lượt dựng cloud.
LONG_CODE_FILES = [".github/workflows/cloud_render_long.yml", "requirements.txt", "app/__init__.py",
                   "app/renderer_long.py", "app/overlay_long.html", "app/audio.py", "app/motion_renderer.py",
                   "app/renderer_v9.py"]
DRAFT_JOB_DIR = "jobs/long_nhap"     # job BẢN NHÁP gửi đi (bản nháp dựng thẳng từ wave, không ghi jobs/ trên máy)
CLOUD_STATE = "_cloud.json"


def _seed_root() -> Path:
    return config.ROOT


def tts_lines(job: dict) -> list[tuple[str, str]]:
    """(khóa, lời) của mọi câu đọc, ĐÚNG như renderer_long.render_segment (lời gốc, giọng/rate của job)."""
    from app import renderer_long as R

    voice, rate = job.get("voice") or "", job.get("rate") or R.DEFAULT_RATE
    out = [(R.tts_key(s["narration"], voice, rate), s["narration"]) for s in R.flatten(job)
           if str(s.get("narration") or "").strip()]
    return list(dict.fromkeys(out))


def tts_nap_dirs(vid: str) -> list[Path]:
    """Bộ đệm giọng trên máy để gom vào assets/tts_long: bộ đệm dựng tại máy (bản thật, bản nháp) + thư mục nạp sẵn
    (ACS_LONG_TTS_NAP/<id>/tts, mặc định ACS_tam/tmp/ky_su/giong_ngang của nap_giong.py)."""
    import os

    nap = Path(os.environ.get("ACS_LONG_TTS_NAP") or (config.ROOT.parent / "ACS_tam" / "tmp" / "ky_su" / "giong_ngang"))
    return [out_dir(vid) / f"_work_{vid}" / "tts", out_dir(vid) / "draft" / f"_work_{vid}" / "tts", nap / vid / "tts"]


def _private_re():
    home = Path.home().name
    return re.compile(r"(?i)(?<![a-z])[a-z]:[\\/]|\\\\|/(?:home|users|mnt|tmp|var)/|[\w.+-]+@[\w-]+\.[\w.]+"
                      + (rf"|\b{re.escape(home)}\b" if len(home) >= 3 else ""))


def _mp3_problem(p: Path) -> str:
    """'' = mp3 thật (khung MPEG / ID3, > 100 byte, thẻ ID3 không chứa đường dẫn máy)."""
    if not p.is_file() or p.stat().st_size <= 100:
        return "không có tiếng"
    if p.suffix.lower() != ".mp3":
        return f"tệp {p.suffix} (giọng SAPI / .wav)"
    b = p.read_bytes()
    if b[:3] == b"ID3" and len(b) > 10:
        n = 10 + ((b[6] & 0x7F) << 21 | (b[7] & 0x7F) << 14 | (b[8] & 0x7F) << 7 | (b[9] & 0x7F))
        if _private_re().search(b[10:n].decode("latin-1")):
            return "thẻ ID3 có đường dẫn / tên máy"
    elif not (b[0] == 0xFF and (b[1] & 0xE0) == 0xE0):
        return f"không phải mp3 (đầu tệp {b[:4].hex()})"
    return ""


def tts_seed(vid: str, job: dict, *, write: bool) -> dict:
    """Gom giọng nạp sẵn của bài vào assets/tts_long/<id>/ để cloud dùng (Quản lý 24/12). Mỗi câu: tts_<khóa>.mp3 +
    tts_<khóa>.json chỉ gồm audio (TÊN tệp), duration, engine, voice, rate, words — không đường dẫn máy. Câu đã có trong
    assets thì kiểm lại; chưa có thì lấy từ bộ đệm trên máy (tts_nap_dirs). Không nhận giọng không phải edge-tts / .wav.
    write=False: chỉ đếm. Trả về {"lines", "have", "copy", "missing", "bad", "files"}."""
    import os
    import shutil

    from app import renderer_long as R

    seed = _seed_root() / R.TTS_SEED_DIR / vid
    priv = _private_re()
    res: dict = {"lines": 0, "have": 0, "copy": [], "missing": [], "bad": [], "files": []}
    for key, text in tts_lines(job):
        res["lines"] += 1
        sj = seed / f"tts_{key}.json"
        if sj.is_file():
            sd = R._seed_tts(key, seed)
            prob = ("json/mp3 hỏng hoặc không phải edge-tts" if sd is None else _mp3_problem(Path(sd["audio"]))
                    or ("json có đường dẫn / tên máy / email" if priv.search(sj.read_text(encoding="utf-8")) else ""))
            if prob:
                res["bad"].append(f"{key}: {prob} ({text[:40]!r})")
            else:
                res["have"] += 1
            continue
        found, why = None, ""
        for d in tts_nap_dirs(vid):
            m = d / f"tts_{key}.json"
            if not m.is_file():
                continue
            try:
                dd = json.loads(m.read_text(encoding="utf-8"))
                a = Path(str(dd.get("audio") or ""))
                a = a if a.is_absolute() else m.parent / a.name
                dur = float(dd.get("duration") or 0)
            except (OSError, ValueError, TypeError) as e:
                why = f"json hỏng ({type(e).__name__})"
                continue
            why = ("không phải edge-tts (engine " + repr(dd.get("engine")) + ")" if dd.get("engine") != "edge"
                   else _mp3_problem(a) or ("" if dur > 0.05 else f"độ dài {dur}"))
            if not why:
                found = (a, dd)
                break
        if found is None:
            (res["bad"] if why else res["missing"]).append(f"{key}: {why or 'chưa nạp'} ({text[:40]!r})")
            continue
        res["copy"].append(key)
        if write:
            a, dd = found
            seed.mkdir(parents=True, exist_ok=True)
            clean = {"audio": f"tts_{key}.mp3", "duration": round(float(dd["duration"]), 4), "engine": "edge",
                     "voice": str(dd.get("voice") or job.get("voice") or ""), "rate": str(dd.get("rate") or job.get("rate") or ""),
                     "words": [{"w": str(w.get("w") or ""), "t0": float(w.get("t0") or 0), "t1": float(w.get("t1") or 0)}
                               for w in dd.get("words") or []]}
            js = json.dumps(clean, ensure_ascii=False)
            if priv.search(js):
                res["bad"].append(f"{key}: json sẽ chứa đường dẫn / tên máy / email — không ghi ({text[:40]!r})")
                res["copy"].remove(key)
                continue
            tmp = seed / f".moi_{key}.mp3"
            shutil.copyfile(a, tmp)
            os.replace(tmp, seed / f"tts_{key}.mp3")
            tj = seed / f".moi_{key}.json"
            tj.write_text(js, encoding="utf-8")
            os.replace(tj, sj)
    for key, _ in tts_lines(job):
        for ext in ("json", "mp3"):
            if (seed / f"tts_{key}.{ext}").is_file():
                res["files"].append(f"{R.TTS_SEED_DIR}/{vid}/tts_{key}.{ext}")
    return res


def cloud_inputs(job: dict) -> list[str]:
    """Tệp dữ liệu (đường dẫn trong dự án) mà renderer_long đọc khi dựng job: clip, ảnh nền map, nhạc nền, và giọng nạp
    sẵn assets/tts_long/<id>/ của các câu trong job (chỉ tệp đã có — bài EN không có thư mục này → như cũ)."""
    from app import renderer_long as R

    out: list[str] = []
    for s in R.flatten(job):        # clip, ảnh nền map/geo, ảnh nền chương, ảnh đầu hàng bảng (chung với workflow)
        out += [p for _, p in R.scene_assets(s)]
    bgm = str(job.get("bgm") or f"assets/bgm/{R.DEFAULT_BGM}")
    out.append(bgm)
    seed = _seed_root() / R.TTS_SEED_DIR / str(job.get("id") or "")
    if job.get("id") and seed.is_dir():
        for key, _ in tts_lines(job):
            for ext in ("json", "mp3"):
                if (seed / f"tts_{key}.{ext}").is_file():
                    out.append(f"{R.TTS_SEED_DIR}/{job['id']}/tts_{key}.{ext}")
    return list(dict.fromkeys(x.replace("\\", "/").lstrip("/") for x in out))


def cloud_code_check() -> list[tuple[str, str]]:
    """[(tệp code, same | differs | missing_remote | missing_local)] — so blob sha máy nhà với nhánh main (chỉ ĐỌC)."""
    from app.pipeline import cloud as C

    res = []
    for f in LONG_CODE_FILES:
        p = config.ROOT / f
        if not p.exists():
            res.append((f, "missing_local"))
            continue
        rs = C.remote_sha(f)
        res.append((f, "missing_remote" if rs is None else ("same" if rs == C.git_blob_sha(p) else "differs")))
    return res


def _trigger_long(job_rel: str, segs: int, name: str) -> tuple[str, str]:
    """Gọi cloud_render_long.yml, trả về (run_id, lúc gọi) — tìm run mới như cloud.trigger_render."""
    import time
    from datetime import datetime, timedelta, timezone

    from app.pipeline import cloud as C

    t0 = datetime.now(timezone.utc) - timedelta(seconds=5)
    r = C.gh(["workflow", "run", LONG_WORKFLOW, "--repo", config.REPO, "-f", f"job_file={job_rel}",
              "-f", f"segments={json.dumps(list(range(segs)))}", "-f", f"name={name}"])
    if r.returncode != 0:
        raise PipelineError(f"Không gọi được {LONG_WORKFLOW}: {(r.stderr or r.stdout)[:300]}")
    for _ in range(24):
        time.sleep(5)
        lr = C.gh(["run", "list", "--repo", config.REPO, "--workflow", LONG_WORKFLOW, "--event", "workflow_dispatch",
                   "--limit", "10", "--json", "databaseId,createdAt"])
        if lr.returncode != 0 or not lr.stdout.strip():
            continue
        runs = [x for x in json.loads(lr.stdout) if C._parse_ts(x["createdAt"]) >= t0]
        if runs:
            runs.sort(key=lambda x: x["createdAt"])
            return str(runs[0]["databaseId"]), t0.strftime("%Y-%m-%dT%H:%M:%SZ")
    raise PipelineError(f"Đã gọi {LONG_WORKFLOW} nhưng không thấy run mới sau 2 phút — xem tab Actions trên GitHub")


# ---- tải thành phẩm từ release: tải NỐI TIẾP được (Kỹ sư 24/12; trước đây gh release download hết giờ 900 s với
# tệp 159 MB khi mạng chậm, phải tải lại từ đầu). curl -C - vào <tệp>.part, so sha256 với digest GitHub ghi cho tệp,
# đúng mới đổi tên thành tệp thật. Hết giờ / đứt mạng: .part còn nguyên, chạy lại lệnh là tải tiếp từ chỗ dở.
DL_DEADLINE_MIN = float(__import__("os").environ.get("ACS_LONG_DL_MIN", "").strip() or 180)   # cả bước tải
DL_ATTEMPT_SEC = float(__import__("os").environ.get("ACS_LONG_DL_ATTEMPT_SEC", "").strip() or 0)  # 0 = không giới hạn (để thử)
DL_STALL = (2000, 90)      # curl bỏ lượt nếu < 2 KB/s suốt 90 s → lượt sau tải nối tiếp
DL_STUCK_MAX = 8           # số lượt liên tiếp không thêm được byte nào thì dừng (giữ .part)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def release_asset_info(names: list[str]) -> dict[str, dict]:
    """name → {name, size, sha256, url} của các tệp trên release (đọc qua gh api, không in token)."""
    from app.pipeline import cloud as C

    def pick(a: dict) -> dict:
        d = str(a.get("digest") or "")
        return {"name": a["name"], "size": int(a.get("size") or 0), "url": a.get("browser_download_url") or "",
                "sha256": d.split(":", 1)[1].lower() if d.lower().startswith("sha256:") else ""}

    r = C.gh(["api", f"repos/{config.REPO}/releases/tags/{config.RELEASE_TAG}"], timeout=180)
    if r.returncode != 0:
        raise PipelineError(f"Không đọc được release {config.RELEASE_TAG}: {(r.stderr or '')[:200]}")
    rel = json.loads(r.stdout)
    got = {a["name"]: pick(a) for a in rel.get("assets", [])}
    if any(n not in got for n in names):          # danh sách nhúng có thể bị cắt khi release có quá nhiều tệp
        r = C.gh(["api", "--paginate", f"repos/{config.REPO}/releases/{rel.get('id')}/assets?per_page=100",
                  "--jq", ".[] | {name, size, digest, browser_download_url}"], timeout=600)
        for line in (r.stdout or "").splitlines():
            if line.strip():
                a = json.loads(line)
                got[a["name"]] = pick(a)
    miss = [n for n in names if n not in got]
    if miss:
        raise PipelineError(f"Release {config.RELEASE_TAG} không có: {', '.join(miss)}")
    return {n: got[n] for n in names}


def _curl_once(curl: str, a: dict, part: Path, timeout: float) -> tuple[int, str]:
    """Một lượt curl tải nối tiếp vào part; in tiến độ mỗi ~2 phút. Trả (mã thoát, lỗi)."""
    import time

    cmd = [curl, "-sS", "-L", "--fail", "-C", "-", "--connect-timeout", "30", "--speed-limit", str(DL_STALL[0]),
           "--speed-time", str(DL_STALL[1]), "-o", str(part), a["url"]]
    if DL_ATTEMPT_SEC > 0:
        cmd[1:1] = ["--max-time", str(int(DL_ATTEMPT_SEC))]
    pr = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                          errors="replace")
    t0 = time.monotonic()
    b0 = part.stat().st_size if part.exists() else 0
    while True:
        try:
            pr.wait(timeout=120)
            break
        except subprocess.TimeoutExpired:
            now = part.stat().st_size if part.exists() else 0
            el = time.monotonic() - t0
            log(f"    tải {a['name']}: {now / 1e6:.1f}/{a['size'] / 1e6:.1f} MB ({(now - b0) / 1e3 / el:.0f} KB/s)")
            if el > timeout:
                pr.kill()
                pr.wait()
                return 28, f"hết {timeout:.0f}s của bước tải"
    err = "\n".join(x for x in (pr.stderr.read() or "").splitlines() if "Debug-enabled" not in x).strip()
    return pr.returncode, err


def download_release_resumable(names: list[str], dest: Path) -> None:
    """Tải các tệp release về dest, nối tiếp được, kiểm size + sha256; lỗi thì giữ .part và báo chạy lại lệnh."""
    import shutil
    import time

    from app.pipeline import cloud as C

    dest.mkdir(parents=True, exist_ok=True)
    curl = shutil.which("curl")
    info = release_asset_info(names)
    if not curl or not all(a["url"] for a in info.values()):
        log("  (không có curl / URL tải — tải bằng gh release download, không nối tiếp được)")
        C.download_assets(names, dest)
        return
    deadline = time.monotonic() + DL_DEADLINE_MIN * 60
    for n in names:
        a = info[n]
        final, part = dest / n, dest / (n + ".part")
        if final.is_file() and final.stat().st_size == a["size"] and (not a["sha256"] or _sha256(final) == a["sha256"]):
            log(f"    {n}: đã có, đúng sha256 — bỏ qua")
            continue
        stuck = 0
        while True:
            have = part.stat().st_size if part.exists() else 0
            if have > a["size"]:
                part.unlink()
                have = 0
            if have < a["size"]:
                left = deadline - time.monotonic()
                if left <= 0:
                    raise PipelineError(f"Tải {n} chưa xong sau {DL_DEADLINE_MIN:.0f} phút ({have / 1e6:.1f}/"
                                        f"{a['size'] / 1e6:.1f} MB, giữ {part.name}) — chạy lại lệnh để tải nối tiếp")
                if have:
                    log(f"    {n}: tải nối tiếp từ {have / 1e6:.1f}/{a['size'] / 1e6:.1f} MB")
                rc, err = _curl_once(curl, a, part, left)
                now = part.stat().st_size if part.exists() else 0
                if rc == 22 and "404" in err and not now:
                    log(f"    {n}: URL công khai trả 404 (repo riêng tư?) — tải bằng gh, không nối tiếp")
                    C.download_assets([n], dest)
                    break
                if rc == 33:                      # máy chủ không nhận tải nối tiếp → tải lại từ đầu
                    part.unlink(missing_ok=True)
                stuck = 0 if now > have else stuck + 1
                if now < a["size"]:
                    if stuck >= DL_STUCK_MAX:
                        raise PipelineError(f"Tải {n} đứng {stuck} lượt liền (curl {rc}: {err[:150]}); giữ {part.name} "
                                            f"({now / 1e6:.1f}/{a['size'] / 1e6:.1f} MB) — chạy lại lệnh để tải nối tiếp")
                    wait = min(60, 5 * (stuck + 1))
                    log(f"    {n}: {now / 1e6:.1f}/{a['size'] / 1e6:.1f} MB, curl {rc} ({err[:120] or 'ngắt'}) — "
                        f"thử lại sau {wait}s")
                    time.sleep(wait)
                    continue
            if a["sha256"] and _sha256(part) != a["sha256"]:
                stuck += 1
                part.unlink()
                if stuck >= DL_STUCK_MAX:
                    raise PipelineError(f"Tải {n}: sha256 lệch {stuck} lần liền")
                log(f"    {n}: sha256 lệch với release — tải lại từ đầu")
                continue
            part.replace(final)
            log(f"    {n}: xong {a['size'] / 1e6:.1f} MB{', sha256 khớp' if a['sha256'] else ''}")
            break


def _job_fp(job: dict) -> str:
    """Dấu vân tay nội dung job (không phụ thuộc xuống dòng / thứ tự khóa)."""
    return hashlib.sha1(json.dumps(job, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def _same_job_on_repo(job_rel: str, job: dict) -> bool | None:
    """Job trên repo (bản run dở đã dựng) có giống job hiện tại? None = không đọc được (mạng / không có tệp)."""
    from app.pipeline import cloud as C

    r = C.gh(["api", f"repos/{config.REPO}/contents/{job_rel}", "-H", "Accept: application/vnd.github.raw"], timeout=120)
    if r.returncode != 0:
        return None
    try:
        return _job_fp(json.loads(r.stdout)) == _job_fp(job)
    except ValueError:
        return None


def render_cloud(vid: str, job: dict, od: Path, n_segs: int, *, draft: bool, dry_run: bool, wait_min: int = 90) -> dict:
    """Dựng trên GitHub: đẩy job + clip/ảnh/nhạc (chỉ tệp khác bản trên repo, như Short), gọi cloud_render_long.yml (ma
    trận theo đoạn rồi ghép), chờ, tải thành phẩm từ release về `od` y như dựng tại máy, rồi ghi DB (trừ bản nháp).
    Code cloud KHÔNG tự đẩy: khác bản trên repo thì chặn. Lượt dở (máy tắt / hết giờ chờ) chạy lại lệnh là chờ tiếp run cũ."""
    from app.pipeline import cloud as C

    name = f"{vid}__nhap" if draft else vid
    job_rel = f"{DRAFT_JOB_DIR}/{vid}.json" if draft else f"jobs/{vid}.json"
    from app import renderer_long as RL

    ts = None
    if str(job.get("language") or "") in RL.TTS_SEED_ONLY_LANGS:      # bài VI: runner KHÔNG tự đọc (Quản lý 24/12)
        ts = tts_seed(vid, job, write=not dry_run)
        ts_bad = ([f"thiếu {len(ts['missing'])}/{ts['lines']} câu nạp sẵn: " + "; ".join(ts["missing"][:3])
                   + (" …" if len(ts["missing"]) > 3 else "")] if ts["missing"] else []) + ts["bad"][:5]
        log(f"  [{vid}] GIỌNG NẠP SẴN ({RL.TTS_SEED_DIR}/{vid}): {ts['lines']} câu, có sẵn {ts['have']}, "
            f"{'sẽ gom' if dry_run else 'vừa gom'} {len(ts['copy'])}, thiếu {len(ts['missing'])}, hỏng {len(ts['bad'])}")
        if ts_bad:
            if dry_run:
                log(f"  [{vid}] CLOUD: SẼ CHẶN — bài tiếng Việt chỉ dựng cloud bằng giọng nạp sẵn: {' | '.join(ts_bad)}")
            else:
                raise PipelineError(f"{vid}: DỪNG trước khi đẩy — bài tiếng Việt chỉ dựng cloud bằng giọng nạp sẵn, runner "
                                    f"không tự đọc: {' | '.join(ts_bad)}")
    inputs = cloud_inputs(job)
    miss = [f for f in inputs if not (config.ROOT / f).is_file()]
    for f in inputs:
        if f not in miss:
            C.check_safe_to_sync(f)
    st_path = od / CLOUD_STATE
    state = read_json(st_path, {}) if st_path.exists() else {}
    resume = bool(state.get("run_id")) and not state.get("done") and state.get("name") == name
    fp = _job_fp(job)
    if resume:                      # chỉ nối run dở khi job y như lúc gọi run đó (Kỹ sư 24/12: nháp 2 D1 suýt tải lại nháp 1)
        same = state["job_fp"] == fp if state.get("job_fp") else _same_job_on_repo(job_rel, job)
        if same is False:
            log(f"  [{vid}] CLOUD: run dở {state['run_id']} dựng job CŨ (job đã đổi) — bỏ qua, gọi run mới")
            resume = False
        elif same is None:
            log(f"  [{vid}] CLOUD: không so được job với run dở {state['run_id']} (mạng?) — coi như cùng job, chờ tiếp")
    if dry_run:
        code = cloud_code_check()
        bad = [f"{f} ({s})" for f, s in code if s != "same"]
        tree = C.remote_blobs("") or {}
        todo = [f for f in inputs if f not in miss and tree.get(f) != C.git_blob_sha(config.ROOT / f)]
        mb = sum((config.ROOT / f).stat().st_size for f in todo) / 1e6
        log(f"  [{vid}] CLOUD: {n_segs} đoạn → {n_segs} máy dựng song song + 1 máy ghép ({LONG_WORKFLOW}); "
            f"thành phẩm {name}.mp4 trên release {config.RELEASE_TAG} → tải về {od}")
        log(f"  [{vid}] CLOUD: SẼ đẩy job {job_rel} + {len(todo)}/{len(inputs) - len(miss)} tệp dữ liệu khác repo "
            f"({mb:.1f} MB): " + (", ".join(todo[:8]) + (" …" if len(todo) > 8 else "") if todo else "không có"))
        if miss:
            log(f"  [{vid}] CLOUD: SẼ CHẶN — thiếu tệp trên máy: {', '.join(miss)}")
        if bad:
            log(f"  [{vid}] CLOUD: SẼ CHẶN — code trên GitHub khác máy (Quản lý soát rồi đẩy): {', '.join(bad)}")
        if resume:
            log(f"  [{vid}] CLOUD: có run dở {state['run_id']} — chạy thật sẽ chờ tiếp run đó, không gọi run mới")
        return {"video_id": vid, "dry_run": True, "segments": n_segs, "cloud": True, "push": todo, "code_bad": bad,
                "missing": miss}
    if miss:
        raise PipelineError(f"{vid}: thiếu tệp trên máy, không dựng cloud được: {', '.join(miss)}")
    od.mkdir(parents=True, exist_ok=True)
    if not resume:
        bad = [f"{f} ({s})" for f, s in cloud_code_check() if s != "same"]
        if bad:
            raise PipelineError(f"{vid}: code trên GitHub khác máy — nhờ Quản lý đẩy trước: {', '.join(bad)}")
        sources = {}
        if draft:                        # job nháp không có ở jobs/ trên máy: ghi ra thư mục tạm NGOÀI dự án (output/ bị cấm
            import os                    # đẩy) rồi đẩy lên jobs/long_nhap/

            jd = Path(os.environ.get("ACS_LONG_TMP") or (config.ROOT.parent / "ACS_tam" / "tmp" / "long_cloud"))
            jd.mkdir(parents=True, exist_ok=True)
            jf = jd / f"{vid}.json"
            jf.write_text(json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8")
            sources[job_rel] = jf
        else:
            sources[job_rel] = job_path(vid)
        from app.pipeline import gitpush  # job đẩy từ sources không có bản gốc để lùi contents API → git hỏng thì dừng

        gitpush.push_files([*inputs, job_rel], label=vid, sources=sources, batch_bytes=LONG_BATCH_BYTES)
        run_id, t0 = _trigger_long(job_rel, n_segs, name)
        state = {"run_id": run_id, "triggered_at": t0, "name": name, "job": job_rel, "segments": n_segs, "done": False,
                 "url": f"https://github.com/{config.REPO}/actions/runs/{run_id}", "job_fp": fp}
        st_path.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
        log(f"  [{vid}] CLOUD đã gọi run {run_id}: {state['url']}")
    else:
        log(f"  [{vid}] CLOUD: chờ tiếp run dở {state['run_id']}")
    st = C.wait_run(state["run_id"], timeout_min=wait_min)
    if st.get("status") != "completed":
        raise PipelineError(f"{vid}: run {state['run_id']} chưa xong sau {wait_min} phút — chạy lại lệnh để chờ tiếp")
    if st.get("conclusion") != "success":
        state["done"] = True
        state["conclusion"] = st.get("conclusion")
        st_path.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
        raise PipelineError(f"{vid}: run {state['run_id']} {st.get('conclusion')} — xem {state.get('url')}")
    names = [f"{name}.mp4", f"{name}_render.json", f"{name}_chapters.txt"] + \
            [f"{name}_seg{k:02d}.json" for k in range(int(state.get("segments") or n_segs))]
    download_release_resumable(names, od)
    if name != vid:                      # bản nháp: đổi về tên như dựng tại máy
        for n in names:
            (od / n).replace(od / n.replace(name, vid, 1))
    info = json.loads((od / f"{vid}_render.json").read_text(encoding="utf-8"))
    info.update(path=str(od / f"{vid}.mp4"), cloud_run=state["run_id"])
    (od / f"{vid}_render.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    state["done"] = True
    state["conclusion"] = "success"
    st_path.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"  [{vid}] CLOUD xong: {info['duration'] / 60:.1f} phút → {info['path']}")
    if draft:
        log(f"  [{vid}] BẢN NHÁP (cloud) — không ghi DB")
        return info
    _register_rendered(vid, job, info)
    return info


def _register_rendered(vid: str, job: dict, info: dict) -> None:
    from app.pipeline.common import probe_video, set_fields, set_status

    rec = get_rec(vid)
    if not rec:
        log(f"  [{vid}] (chưa có dòng DB — chạy build) — không ghi DB")
        return
    fields: dict[str, Any] = {"video_path": info["path"], "qa_eye": "", "qa_eye_note": "", "qa_eye_by": "",
                              "qa_eye_at": "", "qa_status": "unchecked", "qa_version": "", "qa_score": 0}
    dur = float(probe_video(Path(info["path"])).get("duration") or 0)
    if dur > 0:
        fields["duration_sec"] = round(dur, 2)
    th = thumb_path(job)
    if th.exists():
        fields["thumbnail_path"] = str(th)
    desc = fill_chapters(rec.get("description") or "", job, info.get("chapters") or "")
    if desc is not None and desc != (rec.get("description") or ""):
        fields["description"] = desc        # chỉ thay đúng khối mốc chương; phần web sửa giữ nguyên
    elif desc is None:
        log(f"  [{vid}] mô tả không còn {CHAPTERS_MARK} / tiêu đề chương — KHÔNG tự đặt mốc chương (cổng sẽ báo)")
    set_fields(vid, **fields)
    set_status(vid, "rendered")


def render_meta(vid: str) -> dict | None:
    p = out_dir(vid) / f"{vid}_render.json"
    if not p.exists():
        return None
    info = json.loads(p.read_text(encoding="utf-8"))
    segs = []
    for k in range(int(info.get("segments") or 0)):
        sp = out_dir(vid) / f"{vid}_seg{k:02d}.json"
        if sp.exists():
            segs.append(json.loads(sp.read_text(encoding="utf-8")))
    info["segment_meta"] = segs
    off = 0.0
    timeline = []
    for m in sorted(segs, key=lambda x: x["segment"]):
        for s in m["scenes"]:
            timeline.append({**s, "t_video": round(off + s["t0"], 3)})
        off += m["duration"]
    info["timeline"] = timeline
    return info


# ================================================================ kiểm trước khi dựng + dải đen khung 16:9
def visible_bars_16x9(src: dict, W: int, H: int) -> dict:
    """Px dải đen nguồn → px thấy trên video 1920x1080 của renderer_long (phủ kín 1958x1102 rồi cắt 1920x1080, trôi
    ±14/±8 px: phần bị cắt mỗi mép nhỏ hơn đi một khoảng trôi)."""
    k = max(1958 / W, 1102 / H)
    hx = max(0.0, (W - (1920 + 28) / k) / 2)
    hy = max(0.0, (H - (1080 + 16) / k) / 2)
    return {"top": max(0.0, src.get("top", 0) - hy) * k, "bottom": max(0.0, src.get("bottom", 0) - hy) * k,
            "left": max(0.0, src.get("left", 0) - hx) * k, "right": max(0.0, src.get("right", 0) - hx) * k}


def _voice_scene_dur(job: dict, s: dict, last: bool, dirs: list[Path], seed: Path | None) -> float | None:
    """Thời lượng cảnh ĐÚNG như renderer_long.render_segment (R.scene_dur + đuôi câu cuối bài) theo giọng ĐÃ có của câu — bộ đệm
    dựng / bản nháp / giong_ngang nạp sẵn (tts_nap_dirs) / assets/tts_long (R._known_tts, không bao giờ đọc mới). None = câu
    chưa có giọng."""
    from app import renderer_long as R

    narr = s.get("narration") or ""
    if not str(narr).strip():
        return R.scene_dur(s, None)
    voice, rate = job.get("voice") or "", job.get("rate") or R.DEFAULT_RATE
    tts = next((d for d in (R._known_tts(narr, voice, rate, c, seed) for c in dirs) if d), None)
    if not tts:
        return None
    dur = R.scene_dur(s, tts)
    if last:                    # câu cuối của bài: lặng ≥ END_TAIL (như render_segment)
        dur = max(dur, round(R.LEAD + float(tts["duration"]) + R.END_TAIL, 3))
    return dur


def scene_windows(job: dict, meta: dict | None = None) -> list[dict]:
    """Cảnh quay + đoạn clip dùng: theo mốc dựng thật nếu có (real); chưa dựng thì theo GIỌNG ĐÃ CÓ của câu (_voice_scene_dur —
    Quản lý 25/12: long_d05 bị chặn dựng oan vì ước theo số từ báo trùng 0,4–1,2 s); câu chưa có giọng mới ước theo số từ (est)."""
    from app import renderer_long as R

    real = {}
    if meta:
        for s in meta.get("timeline") or []:
            real[s["idx"]] = s
    flat = R.flatten(job)
    vid = str(job.get("id") or "")
    dirs, seed = tts_nap_dirs(vid), R.tts_seed_dir(vid)
    seed = seed if seed.is_dir() else None
    out = []
    for s in flat:
        if s["type"] != "clip" or not str(s.get("source_clip") or "").strip():
            continue
        r = real.get(s["idx"])
        vd = None if r else _voice_scene_dur(job, s, s["idx"] == len(flat) - 1, dirs, seed)
        dur = float(r["dur"]) if r else vd if vd is not None else R.estimate_dur(s)
        out.append({"idx": s["idx"], "chapter_no": s["chapter_no"], "clip": s.get("source_clip") or "",
                    "off": float(s.get("clip_offset") or 0.0), "dur": dur, "t_video": (r or {}).get("t_video"),
                    "label": s.get("label") or "", "real": bool(r), "est": not r and vd is None})
    return out


def bars_check(job: dict, meta: dict | None = None) -> tuple[list[str], list[str]]:
    from app import media_check as M

    red, yel = [], []
    for w in scene_windows(job, meta):
        p = _abs(w["clip"])
        if not p.exists():
            continue
        eb = M.edge_bars(p, w["off"], max(0.5, w["dur"]))
        if not eb["samples"]:
            continue
        src = M._stable_src(eb)
        vis = visible_bars_16x9(src, eb["w"], eb["h"])
        worst = max(vis.values())
        if worst < RULES["bar_warn_px"]:
            continue
        where = f"@{w['t_video']:.1f}s video" if w.get("t_video") is not None else f"cảnh {w['idx']}"
        msg = (f"{where} {p.name} {w['off']:.1f}–{w['off'] + w['dur']:.1f}s: dải đen thấy trên khung 16:9 "
               f"{M._bars_txt(vis)} px (nguồn {eb['w']}x{eb['h']}: {M._bars_txt(src)} px)")
        (red if worst >= RULES["bar_block_px"] else yel).append(msg)
    return red, yel


def _vn(dt) -> str:
    from datetime import timedelta, timezone

    return dt.astimezone(timezone(timedelta(hours=7))).strftime("%d/%m/%Y %H:%M")


def _when(v):
    from app.pipeline import schedule

    try:
        return schedule.parse_when(v) if v else None
    except Exception:
        return None


def _csv_air() -> dict:
    """db_id → (published_utc, privacy) từ CSV Phân tích (team/analyst/data/videos_*.csv), file mới ghi đè file cũ —
    cùng nguồn ngày với trang Nguồn của web (luật 14 ngày dùng ngày đăng, KHÔNG dùng created_at)."""
    import csv
    from datetime import datetime, timezone

    out = {}
    for f in sorted((config.ROOT / "team" / "analyst" / "data").glob("videos_*.csv")):
        try:
            with f.open(encoding="utf-8-sig", newline="") as fh:
                for row in csv.DictReader(fh):
                    vid, s = (row.get("db_id") or "").strip(), (row.get("published_utc") or "").strip()
                    if not vid or not s:
                        continue
                    try:
                        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
                    except ValueError:
                        continue
                    out[vid] = (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc),
                                (row.get("privacy") or "").strip().lower())
        except (OSError, csv.Error):
            continue
    return out


def air_date(rec: dict, csvd: dict, now) -> tuple:
    """(ngày, trạng thái) lên sóng của 1 video: "aired" đã công khai; "scheduled" đã hẹn giờ chưa tới; "held" giữ
    riêng tư; "none" chưa đăng (chưa có ngày)."""
    pub = csvd.get(rec["id"])
    if pub and pub[1] in ("", "public"):
        return pub[0], "aired"
    if (rec.get("youtube_status") or "") == "held_private":
        return None, "held"
    sched = _when(rec.get("scheduled_at"))
    if rec.get("status") == "published" or (rec.get("youtube_video_id") or "").strip():
        if sched:
            return sched, ("aired" if sched <= now else "scheduled")
        return (pub[0], "aired") if pub else (None, "none")
    return (sched, "planned") if sched else (None, "none")


def _short_windows(rec: dict, clip: str) -> list[tuple[float, float, bool]]:
    """Đoạn giây (đầu, cuối, là_ước_lượng) Short đã dùng của clip, theo kịch bản Short (script_json / jobs/<id>.json).
    Short không lưu độ dài từng cảnh → ước từ lời (+44 %, ~3,2 từ/giây) và làm như renderer_v9 (offset quay vòng).
    Không có clip_offset → coi như dùng cả clip."""
    from app import media_check

    try:
        job = json.loads(rec.get("script_json") or "{}") if isinstance(rec.get("script_json"), str) else (rec.get("script_json") or {})
    except Exception:
        job = {}
    if not job.get("shots"):
        jp = config.ROOT / "jobs" / f"{rec['id']}.json"
        try:
            job = json.loads(jp.read_text(encoding="utf-8")) if jp.exists() else {}
        except Exception:
            job = {}
    out = []
    cdur = None
    for sh in job.get("shots") or []:
        if str(sh.get("source_clip") or "") != clip:
            continue
        if cdur is None:
            try:
                cdur = max(4.0, float(media_check.probe(_abs(clip))["dur"]))
            except Exception:
                cdur = 0.0
        words = len(str(sh.get("narration") or "").split())
        seg = max(1.1, words / 3.2 + 0.45)
        if "clip_offset" not in sh or not cdur:
            out.append((0.0, cdur or 9999.0, True))
            continue
        off = float(sh["clip_offset"]) % max(0.5, cdur - seg - 0.3)
        out.append((off, off + seg, True))
    return out


def _union(wins: list[tuple[float, float]]) -> list[tuple[float, float]]:
    out: list[list[float]] = []
    for a, b in sorted(wins):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]


def _overlap(a: float, b: float, wins: list[tuple[float, float]]) -> float:
    return sum(max(0.0, min(b, y) - max(a, x)) for x, y in _union(wins))


def clip_users(channel_id: str, exclude: set[str]) -> dict[str, set[str]]:
    """clip → các video cùng kênh dùng nó: bảng qa_source_usage (Short đã QA) + kịch bản mọi video trong DB (cả bài
    ngang, cả Short chưa dựng). Bỏ video đã loại mà chưa từng lên YouTube."""
    from app import db

    users: dict[str, set[str]] = {}
    with db.get_conn() as conn:
        rows = conn.execute("SELECT id, status, youtube_video_id, script_json FROM videos WHERE channel_id = ?",
                            (channel_id,)).fetchall()
        dead = {r[0] for r in rows if r[1] == "rejected" and not (r[2] or "").strip()}
        for vid, src in conn.execute("SELECT video_id, source_id FROM qa_source_usage WHERE channel_id = ?",
                                     (channel_id,)).fetchall():
            if vid not in exclude and vid not in dead:
                users.setdefault(str(src), set()).add(vid)
        for vid, _st, _yt, sj in rows:
            if vid in exclude or vid in dead or not sj:
                continue
            try:
                j = json.loads(sj)
            except Exception:
                continue
            clips = [s.get("source_clip") for s in j.get("shots") or []] + [s.get("source_clip") for s in flat_scenes(j)]
            for c in clips:
                if c:
                    users.setdefault(str(c), set()).add(vid)
    return users


def reuse_check(job: dict, meta: dict | None = None, rec: dict | None = None, now=None) -> tuple[list[str], list[str], Any]:
    """L10 của bài ngang (Quản lý 23/12 tối). Trả (đỏ, vàng, ngày sớm nhất được đăng | None).
      - mỗi clip tối đa 2 lần trong bài, lần hai đoạn khác (chồng > 0,3 s là đỏ);
      - clip của video ngang khác cùng kênh: đỏ;
      - clip của Short cùng kênh (trừ short_spinoffs): Short phải lên sóng ≥ 14 ngày trước ngày đăng bài ngang
        (scheduled_at của bài; chưa hẹn thì tính như hôm nay), không thì ĐỎ kèm ngày sớm nhất; tổng đoạn giây trùng
        với đoạn Short đã dùng ≤ 10 % thời lượng bài (vượt là đỏ, có trùng mà trong mức là vàng)."""
    from datetime import timedelta

    from app import renderer_long as RL
    from app.pipeline.common import get_rec as _get

    now = now or now_utc()
    hard: list[str] = []          # lỗi chặn cả bước dựng (reuse_conflicts)
    red: list[str] = []
    yel: list[str] = []
    wins = scene_windows(job, meta)
    _EST_YEL.clear()
    by_clip: dict[str, list[dict]] = {}
    for w in wins:
        by_clip.setdefault(w["clip"], []).append(w)
    for clip, ws in by_clip.items():
        name = Path(clip).name
        if len(ws) > RULES["reuse_max_per_clip"]:
            hard.append(f"{name} dùng {len(ws)} lần trong bài (tối đa {RULES['reuse_max_per_clip']})")
            continue
        ws2 = sorted(ws, key=lambda w: w["off"])
        for x, y in zip(ws2, ws2[1:]):
            ov = max(0.0, min(x["off"] + x["dur"], y["off"] + y["dur"]) - max(x["off"], y["off"]))
            if ov > 0.3:
                msg = (f"{name}: hai lần dùng trùng đoạn {ov:.1f}s ({x['off']:.1f}s và {y['off']:.1f}s) — lần hai phải "
                       f"lấy đoạn khác")
                if x.get("est") or y.get("est"):    # cảnh chưa có giọng → ước theo số từ: VÀNG, không chặn dựng (dựng xong mốc thật → ĐỎ)
                    yel.append(msg + " (ước theo số từ — câu chưa có giọng; dựng xong QA máy đo bằng mốc thật)")
                    _EST_YEL.append(yel[-1])
                else:
                    hard.append(msg)
    total = float((meta or {}).get("duration") or 0) or sum(RL.estimate_dur(s) for s in RL.flatten(job))
    mine = _when((rec or {}).get("scheduled_at"))
    pub_at = mine or now
    pub_txt = f"bài ngang hẹn {_vn(mine)}" if mine else "bài ngang chưa hẹn giờ (tính như hôm nay)"
    exclude = set(job.get("short_spinoffs") or []) | {job["id"]}
    users = clip_users(job["channel_id"], exclude)
    csvd = _csv_air()
    gap = timedelta(days=RULES["reuse_gap_days"])
    earliest = None
    unknown_date = False
    date_red: list[str] = []      # luật NGÀY (Short lên sóng ≥ 14 ngày trước) — Giám đốc có thể miễn từng bài
    ov_total = 0.0
    ov_lines: list[str] = []
    seen_short: set[str] = set()
    for clip, ws in by_clip.items():
        name = Path(clip).name
        for oid in sorted(users.get(clip, set())):
            orec = _get(oid) or {"id": oid}
            if oid.startswith(ID_PREFIX) or (orec.get("format") or "") == LONG_FORMAT:
                hard.append(f"{name} đã dùng ở video ngang {oid} (hai video ngang không dùng chung clip)")
                continue
            when, st = air_date(orec, csvd, now)
            if oid not in seen_short:
                seen_short.add(oid)
                if st != "aired":
                    if when:
                        e = when + gap
                        earliest = max(earliest, e) if earliest else e
                        date_red.append(f"Short {oid} chưa lên sóng (hẹn {_vn(when)}) mà bài dùng clip của nó ({name}) — "
                                        f"sớm nhất đăng bài ngang {_vn(e)}")
                    else:
                        unknown_date = True
                        date_red.append(f"Short {oid} chưa lên sóng, chưa có ngày ({st}) mà bài dùng clip của nó ({name}) — "
                                        f"chưa tính được ngày sớm nhất")
                elif pub_at < when + gap:
                    e = when + gap
                    earliest = max(earliest, e) if earliest else e
                    date_red.append(f"Short {oid} lên sóng {_vn(when)}; {pub_txt} — cần cách ≥ {RULES['reuse_gap_days']} "
                                    f"ngày, sớm nhất {_vn(e)}")
            sw = _short_windows(orec, clip)
            if not sw:
                continue
            for w in ws:
                ov = _overlap(w["off"], w["off"] + w["dur"], [(a, b) for a, b, _ in sw])
                if ov > 0.05:
                    ov_total += ov
                    near = ", ".join(f"{a:.1f}–{min(b, 999):.1f}s" for a, b, _ in sw[:2])
                    ov_lines.append(f"{name} {w['off']:.1f}–{w['off'] + w['dur']:.1f}s ↔ {oid} {near} (ước)")
    if ov_lines:
        pct = ov_total / max(total, 1.0)
        msg = (f"trùng đoạn giây với Short {ov_total:.1f}s = {pct:.0%} thời lượng bài: " + "; ".join(ov_lines[:4])
               + (f"; +{len(ov_lines) - 4} chỗ" if len(ov_lines) > 4 else ""))
        if pct > RULES["reuse_overlap_max"]:
            red.append(msg + f" (tối đa {RULES['reuse_overlap_max']:.0%}: cắt đoạn khác từ video gốc)")
        else:
            yel.append(msg + f" (≤ {RULES['reuse_overlap_max']:.0%}, được phép)")
    if earliest and not unknown_date:
        date_red.append(f"NGÀY SỚM NHẤT được đăng bài ngang: {_vn(earliest)} (giờ VN) — đặt scheduled_at từ ngày đó")
    waiver = _l10_waiver(job["id"]) if date_red else None
    if waiver:
        tag = (f"MIỄN luật ngày L10 ({waiver.get('by')} {waiver.get('at') or ''}"
               f"{': ' + str(waiver['note']) if waiver.get('note') else ''})")
        yel = [f"{tag} — {x}" for x in date_red] + yel
        earliest = None
    else:
        red += date_red
    _HARD.clear()
    _HARD.extend(hard)
    return hard + red, yel, earliest


_HARD: list[str] = []
_EST_YEL: list[str] = []         # trùng đoạn chỉ theo số từ ước (câu chưa có giọng): vàng, preflight in ra, không chặn dựng
L10_WAIVER_FILE = config.ROOT / "config" / "long_l10_mien.json"


def _l10_waiver(vid: str) -> dict | None:
    """Miễn luật NGÀY của L10 cho từng bài (Giám đốc quyết, vd D1 24/12 "đăng ngay, không chờ tới 10/01").
    config/long_l10_mien.json: {"<id bài ngang>": {"by": "Giám đốc", "at": "YYYY-MM-DD", "note": "..."}}.
    Chỉ miễn luật ngày (Short lên sóng ≥ 14 ngày trước); trùng đoạn giây > 10 %, dùng clip của video ngang khác,
    1 clip quá 2 lần / lần hai trùng đoạn vẫn ĐỎ. Tệp ngoài job → không làm bản dựng thành cũ."""
    try:
        d = json.loads(L10_WAIVER_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as e:
        log(f"  ⚠ đọc {L10_WAIVER_FILE.name} lỗi ({e}) — không miễn L10")
        return None
    w = d.get(vid) if isinstance(d, dict) else None
    return w if isinstance(w, dict) and w.get("by") else None


def reuse_conflicts(job: dict) -> list[str]:
    """(giữ tên cũ) Các lỗi dùng lại cảnh CHẶN DỰNG: quá 2 lần / lần hai trùng đoạn / clip của video ngang khác.
    Luật ngày lên sóng và % trùng với Short là luật lúc ĐĂNG → chỉ ở cổng (gate), không chặn dựng."""
    reuse_check(job)
    return list(_HARD)


def preflight(job: dict) -> list[str]:
    """Lỗi chặn dựng: nguồn, file clip, đoạn vượt clip, dải đen, dùng lại cảnh, #Shorts."""
    from app import renderer_long as R

    probs = []
    for s in R.flatten(job):
        if s["type"] != "clip":
            if s["type"] in SELF_MADE and not str((s.get("data") or {}).get("source") or "").strip():
                probs.append(f"cảnh {s['idx']} ({s['type']}) thiếu nguồn số liệu")
            continue
        if not str(s.get("source_clip") or "").strip():
            probs.append(f"cảnh {s['idx']}: THIẾU clip ({str(s.get('note') or '').strip()[:60] or 'chưa có source_clip'})")
            continue
        c = caption_of(s)
        if c and re.search(r"\d", str(c.get("text") or "") + str(c.get("sub") or "")) and not str(c.get("source") or "").strip():
            probs.append(f"cảnh {s['idx']}: chữ trên cảnh quay có số mà thiếu caption.source")
        p = _abs(s.get("source_clip") or "")
        if not p.exists():
            probs.append(f"cảnh {s['idx']}: thiếu clip {s.get('source_clip')}")
            continue
        if not (s.get("source") or {}).get("id") and not (s.get("source") or {}).get("url"):
            probs.append(f"cảnh {s['idx']} {p.name}: không rõ nguồn")
    red, _ = bars_check(job)
    probs += red
    probs += [f"dùng lại cảnh: {x}" for x in reuse_conflicts(job)]
    for x in _EST_YEL:
        log(f"  [{job.get('id')}] vàng, không chặn — dùng lại cảnh: {x}")
    if any(_SHORTS.search(t) for t in [job.get("title") or "", job.get("description") or ""] + job.get("hashtags", [])):
        probs.append("có #Shorts trong tiêu đề/mô tả/hashtag")
    return probs


# ================================================================ cổng kiểm video ngang
def _probe_full(p: Path) -> dict:
    from app.pipeline.common import ffmpeg_exe

    r = subprocess.run([ffmpeg_exe(), "-hide_banner", "-i", str(p)], capture_output=True)
    err = r.stderr.decode("utf-8", "ignore")
    out: dict[str, Any] = {"audio": bool(re.search(r"Stream #\S+.*Audio:", err))}
    m = re.search(r"Stream #\S+.*Video:.*?(\d{3,5})x(\d{3,5})", err)
    if m:
        out["w"], out["h"] = int(m.group(1)), int(m.group(2))
    m = re.search(r"([\d.]+) fps", err)
    if m:
        out["fps"] = float(m.group(1))
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    if m:
        out["dur"] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    return out


def gate(vid: str, rec: dict | None = None, job: dict | None = None, meta: dict | None = None,
         with_bars: bool = True, need_eye: bool = True) -> dict:
    """{"red": [{code,text}], "yellow": [...], "checks", "passed"} — cổng riêng của video ngang."""
    rec = rec if rec is not None else (get_rec(vid) or {})
    job = job if job is not None else load_job(vid)
    meta = meta if meta is not None else render_meta(vid)
    red: list[dict] = []
    yel: list[dict] = []
    codes: list[str] = []

    def R(code, text):
        red.append({"code": code, "text": text})

    def Y(code, text):
        yel.append({"code": code, "text": text})

    ch = config.get_channel(job["channel_id"])
    ab = ch.key in AB_KEYS
    mp4 = Path(rec.get("video_path") or (meta or {}).get("path") or "")
    # L1 kỹ thuật
    codes.append("L1_tech")
    info = _probe_full(mp4) if mp4.is_file() else {}
    if not info:
        R("L1_tech", "chưa có file video (chạy render --all)")
    else:
        if (info.get("w"), info.get("h")) != (RULES["w"], RULES["h"]) or abs(float(info.get("fps") or 0) - RULES["fps"]) > 0.05:
            R("L1_tech", f"{info.get('w')}x{info.get('h')} @ {info.get('fps')} fps (bắt buộc 1920x1080 @ 30)")
        if not info.get("audio"):
            R("L1_tech", "không có tiếng")
    # L2 thời lượng
    codes.append("L2_len")
    dur = float(info.get("dur") or (meta or {}).get("duration") or 0)
    if dur and not (RULES["min_sec"] <= dur <= RULES["max_sec"]):
        R("L2_len", f"dài {dur / 60:.1f} phút (cần 4–10 phút)")
    elif dur > RULES["trial_max_sec"]:
        Y("L2_len", f"dài {dur / 60:.1f} phút — giai đoạn thử là 4–6 phút")
    timeline = (meta or {}).get("timeline") or []
    content = [s for s in timeline if s["type"] in SCENE_TYPES]
    # L3 số cảnh
    codes.append("L3_scenes")
    n = len(content) if content else len(flat_scenes(job))
    if not (RULES["min_scenes"] <= n <= RULES["max_scenes"]):
        R("L3_scenes", f"{n} cảnh nội dung (cần {RULES['min_scenes']}–{RULES['max_scenes']})")
    # L4 độ dài cảnh quay
    codes.append("L4_clip_len")
    for s in content:
        if s["type"] != "clip":
            continue
        if ab and s["dur"] > RULES["ab_clip_max_sec"] + 0.05:
            R("L4_clip_len", f"@{s['t_video']:.1f}s cảnh quay {s['dur']:.1f}s > {RULES['ab_clip_max_sec']:.0f}s (kênh A/B)")
        elif not ab and s["dur"] > RULES["cd_clip_warn_sec"]:
            Y("L4_clip_len", f"@{s['t_video']:.1f}s cảnh quay dài {s['dur']:.1f}s")
    # L5 phần tự làm
    codes.append("L5_self")
    if content:
        tot = sum(s["dur"] for s in timeline)
        own = sum(s["dur"] for s in content if s["type"] in SELF_MADE)
        need = RULES["self_share_ab"] if ab else RULES["self_share"]
        if tot and own / tot < need:
            R("L5_self", f"phần tự làm (đồ họa: bảng số, sơ đồ, thẻ trích, mốc, lớp, bảng) {own / tot:.0%} < {need:.0%}")
    # L6 câu miễn trừ (A/B)
    codes.append("L6_disclaimer")
    if ab:
        from app.renderer_v9 import disclaimer_cfg

        seg0 = next((m for m in (meta or {}).get("segment_meta") or [] if m.get("segment") == 0), None)
        if not disclaimer_cfg(job):
            R("L6_disclaimer", "kênh A/B mà job tắt câu miễn trừ Proxima")
        elif seg0 is not None and not seg0.get("disclaimer"):
            R("L6_disclaimer", "đoạn đầu video không hiện câu miễn trừ Proxima")
    # L7 nguồn + mốc chương
    codes.append("L7_sources")
    desc = rec.get("description") or job.get("description") or ""
    for s in flat_scenes(job):
        if s.get("type", "clip") == "clip" and not str(s.get("source_clip") or "").strip():
            R("L7_sources", f"chương {s['chapter_no']}: cảnh THIẾU clip")
            continue
        if s.get("type", "clip") == "clip" and not ((s.get("source") or {}).get("id") or (s.get("source") or {}).get("url")):
            R("L7_sources", f"cảnh quay {Path(str(s.get('source_clip'))).name} không rõ nguồn")
        c = caption_of(s) if s.get("type", "clip") == "clip" else {}
        if c and re.search(r"\d", str(c.get("text") or "") + str(c.get("sub") or "")):
            cs = str(c.get("source") or "").strip()
            if not cs:
                R("L7_sources", f"chữ trên cảnh quay {c.get('text')!r} (chương {s['chapter_no']}) có số mà thiếu nguồn")
            elif re.search(r"(?i)sample|dữ liệu mẫu|not verified|chưa kiểm", cs) and not job.get("sample"):
                R("L7_sources", f"chữ trên cảnh quay {c.get('text')!r}: nguồn là dữ liệu mẫu ({cs[:40]})")
        if s.get("type") in SELF_MADE:
            src = str((s.get("data") or {}).get("source") or "")
            if not src.strip():
                R("L7_sources", f"{s['type']} chương {s['chapter_no']} thiếu nguồn số liệu")
            elif re.search(r"(?i)sample|dữ liệu mẫu|not verified|chưa kiểm", src) and not job.get("sample"):
                R("L7_sources", f"{s['type']} chương {s['chapter_no']}: nguồn số liệu là dữ liệu mẫu ({src[:40]})")
    for sx in job.get("sources") or []:
        key = sx.get("id") or sx.get("url")
        if key and key not in desc:
            R("L7_sources", f"mô tả thiếu nguồn {key}")
    if CHAPTERS_MARK in desc:
        R("L7_sources", "mô tả còn [[CHAPTERS]] — chưa đặt mốc chương (dựng xong mới có)")
    elif meta:
        from app import renderer_long as Rl

        want = [ln.strip() for ln in Rl.chapters_text(meta.get("segment_meta") or []).splitlines() if ln.strip()]
        have = chapter_lines(desc)
        if have != want:
            R("L7_sources", f"mốc chương trong mô tả không khớp bản dựng (mô tả: {have[:3]}…, đúng: {want[:3]}…)")
        starts = [_ts_sec(x.split()[0]) for x in want]
        if len(want) < RULES["chapters_min"] or any(b - a < RULES["chapter_min_sec"] for a, b in zip(starts, starts[1:] + [dur])):
            Y("L7_sources", "mốc chương chưa đủ điều kiện YouTube (≥ 3 mốc, mỗi chương ≥ 10 s) — sẽ không hiện chương")
    if len(desc) > RULES["desc_max"]:
        R("L7_sources", f"mô tả dài {len(desc)} ký tự > {RULES['desc_max']}")
    # L8 dải đen khung 16:9
    codes.append("L8_bars")
    if with_bars:
        br, by = bars_check(job, meta)
        for x in br:
            R("L8_bars", x)
        for x in by:
            Y("L8_bars", x)
    else:                     # web / publish: không đo lại (nặng) — lấy từ báo cáo lệnh qa của ĐÚNG bản dựng này
        rep = _qa_report(rec)
        fresh = rep and mp4.is_file() and rep.get("mp4_mtime") and abs(float(rep["mp4_mtime"]) - mp4.stat().st_mtime) <= 1
        if not fresh:
            R("L8_bars", "chưa đo dải đen cho bản dựng này (chạy long_video qa)")
        else:
            for f in rep.get("red") or []:
                if f.get("code") == "L8_bars":
                    R("L8_bars", f["text"])
            for f in rep.get("yellow") or []:
                if f.get("code") == "L8_bars":
                    Y("L8_bars", f["text"])
    # L9 cảnh vượt độ dài clip (renderer sẽ lặp lại đầu clip)
    codes.append("L9_clip_end")
    from app import media_check as M

    for w in scene_windows(job, meta):
        p = _abs(w["clip"])
        if p.exists():
            cd = M.probe(p)["dur"]
            if w["off"] + w["dur"] > cd + 0.05:
                (Y if w.get("est") else R)("L9_clip_end", f"{p.name}: dùng {w['off']:.1f}–{w['off'] + w['dur']:.1f}s, clip chỉ "
                                           f"dài {cd:.1f}s (lặp lại đầu clip)" + (" — ước theo số từ, câu chưa có giọng"
                                                                                   if w.get("est") else ""))
    # L10 dùng lại cảnh
    codes.append("L10_reuse")
    r10, y10, _early = reuse_check(job, meta, rec)
    for x in r10:
        R("L10_reuse", x)
    for x in y10:
        Y("L10_reuse", x)
    # L11 #Shorts
    codes.append("L11_no_shorts")
    texts = [rec.get("title") or job.get("title") or "", desc] + [str(h) for h in (rec.get("hashtags") or job.get("hashtags") or [])]
    try:
        from app import publisher

        meta_yt = publisher.build_youtube_metadata({**rec, "format": LONG_FORMAT, "description": desc,
                                                    "title": texts[0], "hashtags": texts[2:]})
        texts += [meta_yt["title"], meta_yt["description"]] + meta_yt["tags"]
    except Exception as e:
        Y("L11_no_shorts", f"không dựng được nội dung YouTube để kiểm ({type(e).__name__})")
    if any(_SHORTS.search(t) or t.strip().lstrip("#").lower() == "shorts" for t in texts):
        R("L11_no_shorts", "có #Shorts trong tiêu đề/mô tả/hashtag")
    if (rec.get("format") or LONG_FORMAT) != LONG_FORMAT:
        R("L11_no_shorts", f"format trong DB là {rec.get('format')!r}, cần {LONG_FORMAT}")
    # L12 QA mắt toàn khung 16:9
    codes.append("L12_eye")
    if need_eye:
        eye = (rec.get("qa_eye") or "").strip()
        rep = _qa_report(rec)
        if eye != "pass":
            R("L12_eye", "chưa có QA mắt soi TOÀN KHUNG 16:9 từng cảnh quay (lệnh qa rồi eye pass)")
        elif mp4.is_file() and rep.get("mp4_mtime") and abs(float(rep["mp4_mtime"]) - mp4.stat().st_mtime) > 1:
            R("L12_eye", "QA mắt là của bản dựng cũ — chạy lại qa và soi lại")
    # L13 bố cục đồ họa: tiêu đề chương không chạm vạch/chấm; nét vẽ và nhãn sơ đồ không vào vùng tiêu đề (Quản lý 24/12)
    codes.append("L13_layout")
    # Kiểm bằng ĐÚNG khuôn đã dựng video (bản giữ theo md5) + luật kiểm mới nhất; khuôn đổi mà không còn bản cũ → ĐỎ.
    try:
        cur = khuon_luu()
        used = {m.get("overlay_md5") for m in (meta or {}).get("segment_meta") or []}
        ov_kiem, tag = None, ""
        if mp4.is_file() and used and None not in used and not used <= cur:
            if len(used) == 1:
                ov_kiem = khuon_kiem(next(iter(used)))
                tag = f" [khuôn lúc dựng {next(iter(used))[:8]}]"
            if ov_kiem is None:
                R("L13_layout", "bản dựng làm bằng khuôn đồ họa khác khuôn hiện tại và không còn giữ bản khuôn đó — dựng lại rồi kiểm "
                                "(hình trong video ≠ hình máy kiểm)")
        elif mp4.is_file() and meta and None in used:
            Y("L13_layout", "bản dựng trước 24/12 không ghi khuôn đồ họa: L13 kiểm theo khuôn hiện tại, có thể khác hình trong video")
        for x in layout_check(job, overlay=ov_kiem):
            R("L13_layout", x + tag)
        for x in khuon_cat(job.get("chapters") or []):        # dữ liệu dài hơn mức khuôn vẽ → khuôn cắt im lặng (Quản lý 25/12)
            R("L13_layout", x)
    except Exception as e:
        Y("L13_layout", f"chưa kiểm được bố cục đồ họa ({type(e).__name__}: {str(e)[:100]})")
    # thời gian / kịch bản
    from app.video_stale import stale_message

    st = stale_message({"id": vid, "video_path": str(mp4)}) if mp4.is_file() else None
    if st:
        R("L1_tech", "video_stale: " + st)
    bad = {f["code"] for f in red}
    return {"red": red, "yellow": yel, "checks": len(codes), "passed": len([c for c in codes if c not in bad]),
            "duration": dur, "scenes": n}


def _ts_sec(s: str) -> float:
    parts = [float(x) for x in s.split(":")]
    v = 0.0
    for x in parts:
        v = v * 60 + x
    return v


def _qa_report(rec: dict) -> dict:
    try:
        d = json.loads(rec.get("qa_report_json") or "{}") if isinstance(rec.get("qa_report_json"), str) else (rec.get("qa_report") or {})
    except Exception:
        d = {}
    return d if isinstance(d, dict) and d.get("engine") == ENGINE else {}


def publish_gate(rec: dict) -> str | None:
    """Câu chặn cho publish._gate khi rec là video ngang (None = cho đăng). Không chạy đo dải đen (đã đo ở qa)."""
    if (rec.get("qa_version") or "") != QA_VERSION or (rec.get("qa_status") or "") != "passed":
        return f"QA video ngang chưa đạt ({rec.get('qa_version') or '-'} / {rec.get('qa_status') or '-'}) — chạy long_video qa"
    try:
        g = gate(rec["id"], rec=rec, with_bars=False)
    except Exception as e:
        return f"không chạy được cổng video ngang: {type(e).__name__}: {str(e)[:100]}"
    if g["red"]:
        return "cổng video ngang: " + "; ".join(f"{f['code']}: {f['text']}" for f in g["red"])[:400]
    return None


# ================================================================ QA: cổng máy + bảng khung toàn cảnh
def _font(size: int):
    from PIL import ImageFont

    for f in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"):
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


SHEET_MP4_AT = 0.9                 # khung ở 90 % thời lượng cảnh: chữ / nét vẽ đã hiện đủ (Quản lý 25/12)
SHEET_MP4_COLS, SHEET_MP4_ROWS = 3, 6


def _sheets_from_mp4(vid: str, meta: dict | None, dst: Path) -> list[Path]:
    """Bảng khung cho bài KHÔNG có cảnh quay (toàn đồ họa / ảnh — b05, b06, a06…): mỗi cảnh của bản dựng (timeline trong render meta,
    tính cả thẻ chương) 1 khung lấy từ CHÍNH mp4 đã dựng ở SHEET_MP4_AT thời lượng cảnh, 3 cột × 6 hàng / trang, nhãn số cảnh + giây.
    Khung không lấy được → ô đỏ «KHÔNG LẤY ĐƯỢC KHUNG» (không bỏ im lặng). ffmpeg qua khóa (app/ffmpeg_lock.py), -threads 2."""
    from PIL import Image, ImageDraw

    from app import ffmpeg_lock
    from app.pipeline.common import ffmpeg_exe

    mp4 = Path((meta or {}).get("path") or out_dir(vid) / f"{vid}.mp4")
    tl = [s for s in (meta or {}).get("timeline") or [] if s.get("t_video") is not None]
    if not mp4.is_file() or not tl:
        return []
    total = float((meta or {}).get("duration") or 0.0)
    dst.mkdir(parents=True, exist_ok=True)
    tmp = dst / "_frames"
    tmp.mkdir(exist_ok=True)
    CW, CH, GAP, LAB = 624, 351, 12, 30                    # 3 × 624 + 4 × 12 = 1920
    cells = []
    for s in tl:
        t = float(s["t_video"]) + float(s.get("dur") or 0.0) * SHEET_MP4_AT
        if total > 0:
            t = min(t, total - 0.05)
        fp = tmp / f"k{int(s['idx']):03d}.png"
        with ffmpeg_lock.one_ffmpeg():
            subprocess.run([ffmpeg_exe(), "-v", "error", "-y", "-threads", "2", "-ss", f"{t:.2f}", "-i", str(mp4),
                            "-frames:v", "1", "-vf", f"scale={CW}:{CH}:flags=area", str(fp)], capture_output=True)
        im = None
        if fp.exists():
            with Image.open(fp) as f0:
                im = f0.convert("RGB")
        cells.append((s, t, im))
    pages = []
    per = SHEET_MP4_COLS * SHEET_MP4_ROWS
    font = _font(20)
    for pi in range(0, len(cells), per):
        chunk = cells[pi:pi + per]
        nrow = (len(chunk) + SHEET_MP4_COLS - 1) // SHEET_MP4_COLS
        sheet = Image.new("RGB", (1920, nrow * (LAB + CH + GAP) + GAP), (18, 18, 18))
        d = ImageDraw.Draw(sheet)
        for k, (s, t, im) in enumerate(chunk):
            x = GAP + (k % SHEET_MP4_COLS) * (CW + GAP)
            y = GAP + (k // SHEET_MP4_COLS) * (LAB + CH + GAP)
            d.text((x + 4, y + 3), f"cảnh {s['idx']} @{t:.1f}s | {s.get('type') or ''} | chương {s.get('chapter_no') or '-'}",
                   fill=(255, 220, 0), font=font)
            if im is not None:
                sheet.paste(im, (x, y + LAB))
            else:
                d.rectangle([x, y + LAB, x + CW - 1, y + LAB + CH - 1], outline=(255, 40, 40), width=4)
                d.text((x + 20, y + LAB + CH // 2 - 12), "KHÔNG LẤY ĐƯỢC KHUNG", fill=(255, 40, 40), font=font)
        out = dst / f"{vid}_toan_khung_{pi // per + 1:02d}.jpg"
        sheet.save(out, quality=86)
        pages.append(out)
    for f in tmp.glob("*.png"):
        f.unlink()
    tmp.rmdir()
    return pages


def contact_sheets(vid: str, job: dict, meta: dict | None, dst: Path) -> list[Path]:
    """Mỗi cảnh quay 1 hàng: khung giữa 800x450 + 4 GÓC CẮT 1:1 (400x225 điểm ảnh gốc của khung 1920x1080, để thấy logo /
    con dấu nhỏ) + khung đầu và cuối đoạn dùng. 4 cảnh / trang. Bài KHÔNG có cảnh quay: _sheets_from_mp4 (khung lấy từ chính mp4
    đã dựng, mỗi cảnh 1 khung — Quản lý 25/12)."""
    from PIL import Image, ImageDraw

    from app.pipeline.common import ffmpeg_exe

    wins = scene_windows(job, meta)
    if not wins:                       # toàn đồ họa / ảnh: trước đây 0 trang → eye pass không bao giờ ghi được (b05 7835a866)
        return _sheets_from_mp4(vid, meta, dst)
    dst.mkdir(parents=True, exist_ok=True)
    tmp = dst / "_frames"
    tmp.mkdir(exist_ok=True)
    rows = []
    for w in wins:
        p = _abs(w["clip"])
        if not p.exists():
            continue
        ims = []
        for j, f in enumerate((0.1, 0.5, 0.9)):
            t = w["off"] + w["dur"] * f
            fp = tmp / f"s{w['idx']:03d}_{j}.png"
            subprocess.run([ffmpeg_exe(), "-v", "error", "-y", "-threads", "2", "-ss", f"{t:.2f}", "-i", str(p),
                            "-frames:v", "1", "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,"
                            "pad=1920:1080:(ow-iw)/2:(oh-ih)/2", str(fp)], capture_output=True)
            if fp.exists():
                ims.append(Image.open(fp).convert("RGB"))
        if len(ims) == 3:
            rows.append((w, ims))
    pages = []
    per, RH, LAB = 4, 450, 30
    font = _font(20)
    for pi in range(0, len(rows), per):
        chunk = rows[pi:pi + per]
        sheet = Image.new("RGB", (1920, len(chunk) * (RH + LAB)), (18, 18, 18))
        d = ImageDraw.Draw(sheet)
        for k, (w, (a, mid, b)) in enumerate(chunk):
            y = k * (RH + LAB)
            at = f"@{w['t_video']:.1f}s video" if w.get("t_video") is not None else ""
            d.text((8, y + 4), f"cảnh {w['idx']} {at} | {Path(w['clip']).name} {w['off']:.1f}-{w['off'] + w['dur']:.1f}s | "
                   f"{w['label'][:90]}   [giữa | 4 góc 1:1 | đầu, cuối]", fill=(255, 220, 0), font=font)
            y += LAB
            sheet.paste(mid.resize((800, 450)), (0, y))
            cw, chh = 400, 225
            for q, (x0, y0) in enumerate(((0, 0), (1920 - cw, 0), (0, 1080 - chh), (1920 - cw, 1080 - chh))):
                sheet.paste(mid.crop((x0, y0, x0 + cw, y0 + chh)), (800 + (q % 2) * cw, y + (q // 2) * chh))
            d.line([(1200, y), (1200, y + RH)], fill=(255, 220, 0), width=2)
            d.line([(800, y + chh), (1600, y + chh)], fill=(255, 220, 0), width=2)
            sheet.paste(a.resize((320, 180)), (1600, y + 20))
            sheet.paste(b.resize((320, 180)), (1600, y + 250))
        out = dst / f"{vid}_toan_khung_{pi // per + 1:02d}.jpg"
        sheet.save(out, quality=86)
        pages.append(out)
    for f in tmp.glob("*.png"):
        f.unlink()
    tmp.rmdir()
    return pages


def qa(vid: str, dry_run: bool = False) -> dict:
    """Cổng máy (mọi mục trừ QA mắt) + bảng khung toàn khung cho người soi. Ghi qa_score/qa_status/qa_version long_v1."""
    from app.pipeline.common import set_fields

    rec = get_rec(vid)
    if not rec:
        raise PipelineError(f"không có video {vid}")
    if (rec.get("format") or "") != LONG_FORMAT:
        raise PipelineError(f"{vid} không phải video ngang (format={rec.get('format')})")
    job, meta = load_job(vid), render_meta(vid)
    g = gate(vid, rec=rec, job=job, meta=meta, need_eye=False)
    for f in g["red"]:
        log(f"  [{vid}] ĐỎ   {f['code']}: {f['text']}")
    for f in g["yellow"]:
        log(f"  [{vid}] vàng {f['code']}: {f['text']}")
    score = round(100 * g["passed"] / max(1, g["checks"]))
    status = "passed" if not g["red"] else "failed"
    mp4 = Path(rec.get("video_path") or "")
    pages: list[Path] = []
    if not dry_run and meta:
        pages = contact_sheets(vid, job, meta, out_dir(vid) / "qa_toan_khung")
    report = {"engine": ENGINE, "qa_version": QA_VERSION, "at": iso_z(now_utc()), "score": score, "status": status,
              "red": g["red"], "yellow": g["yellow"], "duration": g["duration"], "scenes": g["scenes"],
              "sheets": [str(p) for p in pages], "mp4_mtime": mp4.stat().st_mtime if mp4.is_file() else None}
    log(f"  [{vid}] QA máy video ngang: {score}/100 {status} | {g['passed']}/{g['checks']} mục"
        + (f" | bảng khung: {len(pages)} trang ở {out_dir(vid) / 'qa_toan_khung'}" if pages else ""))
    if not dry_run:
        set_fields(vid, qa_score=score, qa_status=status, qa_version=QA_VERSION, qa_report_json=report,
                   qa_eye="", qa_eye_note="", qa_eye_by="", qa_eye_at="")
        # CHƯA ghi clip vào qa_source_usage: app/qa.py của Short cho mỗi clip <= 1 video/kênh, nên ghi vào đó sẽ đánh
        # trượt cả Short tách ra từ chính bài ngang (ngoại lệ đã duyệt). Chờ bản sửa ngoại lệ ở qa.py / wave.py.
    return report


def eye(vid: str, verdict: str, note: str, by: str = "Dựng & QA", dry_run: bool = False) -> dict:
    """Kết luận soi mắt TOÀN KHUNG 16:9. pass chỉ khi QA máy long_v1 đạt và đã có bảng khung của đúng bản dựng."""
    from app import db
    from app.pipeline.common import set_fields, set_status

    rec = get_rec(vid)
    if not rec or (rec.get("format") or "") != LONG_FORMAT:
        raise PipelineError(f"{vid}: không phải video ngang")
    if (rec.get("status") or "") not in ("rendered", "qa_failed", "pending_review"):
        raise PipelineError(f"{vid} đang '{rec.get('status')}' — eye chỉ dùng cho rendered/qa_failed/pending_review")
    if verdict not in ("pass", "fail"):
        raise PipelineError("verdict phải là pass hoặc fail")
    if not note.strip():
        raise PipelineError("cần --note (pass: đã soi những gì; fail: lỗi + giây)")
    if verdict == "pass":
        rep = _qa_report(rec)
        mp4 = Path(rec.get("video_path") or "")
        why = []
        if (rec.get("qa_version") or "") != QA_VERSION or (rec.get("qa_status") or "") != "passed":
            why.append(f"QA máy video ngang chưa đạt ({rec.get('qa_version') or '-'} / {rec.get('qa_status')})")
        if not rep.get("sheets"):
            why.append("chưa có bảng khung toàn khung (chạy long_video qa)")
        elif mp4.is_file() and rep.get("mp4_mtime") and abs(float(rep["mp4_mtime"]) - mp4.stat().st_mtime) > 1:
            why.append("bảng khung là của bản dựng cũ — chạy lại long_video qa")
        elif mp4.is_file() and any(not Path(p).is_file() or Path(p).stat().st_mtime < mp4.stat().st_mtime - 1
                                   for p in rep["sheets"]):
            why.append("bảng khung thiếu tệp hoặc cũ hơn video đã dựng — chạy lại long_video qa")
        if why:
            raise PipelineError(f"{vid}: chưa pass được — " + "; ".join(why))
    if dry_run:
        log(f"  [{vid}] SẼ ghi QA mắt toàn khung = {verdict} ({note}) → "
            f"{'pending_review' if verdict == 'pass' else 'qa_failed'}")
        return {"video_id": vid, "verdict": verdict, "dry_run": True}
    set_fields(vid, qa_eye=verdict, qa_eye_note="[toàn khung 16:9] " + note.strip(), qa_eye_by=by, qa_eye_at=iso_z(now_utc()))
    if verdict == "pass":
        set_status(vid, "pending_review")
        set_fields(vid, pipeline_error="")
    else:
        set_status(vid, "qa_failed", f"QA mắt toàn khung ({by}): {note.strip()}")
    db.log_activity(vid, "qa_eye_long_" + verdict, f"{by}: {note.strip()}"[:300])
    return {"video_id": vid, "verdict": verdict, "status": (get_rec(vid) or {}).get("status")}


# ================================================================ ảnh bìa 1280x720
THUMB_HTML = Path(__file__).resolve().parent.parent / "thumb_long.html"


def thumb_path(job: dict) -> Path:
    return config.THUMBS_DIR / job["channel_id"] / f"{job['id']}_custom.jpg"


def _thumb_bg(job: dict, dst: Path) -> Path:
    from app.pipeline.common import ffmpeg_exe

    th = job.get("thumbnail") or {}
    if th.get("bg_image"):
        p = _abs(th["bg_image"])
        if not p.exists():
            raise PipelineError(f"thiếu ảnh nền {th['bg_image']}")
        return p
    clip = th.get("bg_clip") or next((s.get("source_clip") for s in flat_scenes(job) if s.get("source_clip")), None)
    if not clip:
        raise PipelineError("không có clip để lấy nền ảnh bìa (thumbnail.bg_clip)")
    at = float(th.get("bg_at") if th.get("bg_at") is not None else 1.0)
    subprocess.run([ffmpeg_exe(), "-v", "error", "-y", "-threads", "2", "-ss", f"{at:.2f}", "-i", str(_abs(clip)),
                    "-frames:v", "1", "-vf", "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720",
                    "-q:v", "2", str(dst)], capture_output=True)
    if not dst.exists():
        raise PipelineError(f"không lấy được khung {Path(clip).name} @{at}s")
    return dst


def _text_scale(th: dict) -> float:
    """thumbnail.text_scale (tùy chọn, mặc định 1.0): nhân cỡ 3 dòng chữ, khoảng cách và bề rộng khối chữ ảnh bìa.
    Giới hạn 0,6–1,6; sai dạng → 1.0."""
    try:
        return min(1.6, max(0.6, float(th.get("text_scale") or 1.0)))
    except (TypeError, ValueError):
        return 1.0


def make_thumb(job: dict, dry_run: bool = False, force: bool = False) -> Path | None:
    import base64

    from playwright.sync_api import sync_playwright

    from app.motion_renderer import _find_browser_exe

    out = thumb_path(job)
    if out.exists() and not force:
        log(f"  [{job['id']}] ảnh bìa đã có {out} (--force để vẽ lại)")
        return out
    th = job.get("thumbnail") or {}
    if dry_run:
        log(f"  [{job['id']}] SẼ vẽ ảnh bìa 1280x720 → {out} | nền: {th.get('bg_image') or th.get('bg_clip') or 'clip đầu'}"
            f" | chữ: {th.get('kicker', '')} / {th.get('line1', '')} / {th.get('line2', '')}"
            f"{f' | cỡ chữ ×{_text_scale(th):g}' if _text_scale(th) != 1.0 else ''}")
        return None
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp_bg = out.with_name(out.stem + "_bg_tmp.jpg")
    bg = _thumb_bg(job, tmp_bg)
    data = {"bg": "data:image/jpeg;base64," + base64.b64encode(bg.read_bytes()).decode(),
            "accent": job.get("accent_color") or "#FFC400", "kicker": th.get("kicker") or "",
            "line1": th.get("line1") or job.get("title") or "", "line2": th.get("line2") or "", "badge": th.get("badge") or "",
            "sample": bool(job.get("sample")), "text_scale": _text_scale(th)}
    with sync_playwright() as p:
        kw: dict[str, Any] = {"headless": True}
        exe = _find_browser_exe()
        if exe:
            kw["executable_path"] = exe
        b = p.chromium.launch(**kw)
        pg = b.new_page(viewport={"width": RULES["thumb_w"], "height": RULES["thumb_h"]})
        pg.goto(THUMB_HTML.resolve().as_uri(), wait_until="load")
        pg.evaluate("d => window.drawThumb(d)", data)
        pg.wait_for_timeout(150)
        for q in (92, 86, 80, 72, 64):
            raw = pg.screenshot(type="jpeg", quality=q)
            if len(raw) <= RULES["thumb_max_bytes"]:
                break
        b.close()
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_bytes(raw)
    tmp.replace(out)
    if tmp_bg.exists():
        tmp_bg.unlink()
    log(f"  [{job['id']}] ảnh bìa 1280x720 {len(raw) / 1e6:.2f} MB (q={q}) → {out}")
    return out


def thumb_check(path: Path, job: dict, desc: str) -> tuple[list[str], list[str]]:
    from PIL import Image

    red, yel = [], []
    if not path.exists():
        return [f"chưa có ảnh bìa {path.name}"], []
    with Image.open(path) as im:
        if im.size != (RULES["thumb_w"], RULES["thumb_h"]):
            red.append(f"ảnh bìa {im.size[0]}x{im.size[1]} (cần 1280x720)")
    if path.stat().st_size >= 2_000_000:
        red.append(f"ảnh bìa {path.stat().st_size / 1e6:.2f} MB (cần < 2 MB)")
    try:
        from app.pipeline.redflags import title_numbers

        th = job.get("thumbnail") or {}
        txt = " ".join(str(th.get(k) or "") for k in ("kicker", "line1", "line2", "badge"))
        dn = set(title_numbers(desc))
        miss = [n for n in title_numbers(txt) if n not in dn]
        if miss:
            yel.append(f"chữ ảnh bìa có số không thấy trong mô tả: {', '.join(miss)}")
    except Exception:
        pass
    return red, yel


# ================================================================ tự kiểm
def selftest() -> list[str]:
    errs: list[str] = []
    job = {"id": "long_x", "language": "en", "description_intro": "Intro #Shorts line.",
           "sources": [{"id": "dvids:975010", "url": "https://www.dvidshub.net/video/975010", "credit": "Patriot — 38th ADA"}],
           "data_sources": ["CRS report R46463"]}
    d = compose_description(job)
    if "#Shorts" in d or CHAPTERS_MARK not in d or "dvids:975010" not in d or DOD_NOTE not in d or "CRS report" not in d:
        errs.append(f"compose_description: {d!r}")
    # phóng/canh từng cảnh: mặc định đúng bộ lọc cũ; sai số / quá 1,5 → lỗi
    from app import renderer_long as RL

    legacy = ("scale=1958:1102:force_original_aspect_ratio=increase:flags=lanczos,"
              "crop=1920:1080:x='(iw-1920)/2+14*sin(2*PI*t/5.3)':y='(ih-1080)/2+8*cos(2*PI*t/6.1)',"
              f"eq=contrast=1.05:saturation=1.08,setsar=1,fps=30,format=yuv420p,{RL.SDR_PARAMS}")
    if RL.clip_vf(*RL.framing({})) != legacy:
        errs.append("clip_vf mặc định khác bộ lọc cũ")
    if RL.framing({"zoom": 1.4, "anchor": [0.62, 0.4]}) != (1.4, (0.62, 0.4)) or \
            "scale=2742:1542:" not in RL.clip_vf(1.4, (0.62, 0.4)) or "clip(0.6200*iw-960" not in RL.clip_vf(1.4, (0.62, 0.4)):
        errs.append(f"framing/clip_vf phóng 1,4: {RL.clip_vf(1.4, (0.62, 0.4))[:120]}")
    for bad in ({"zoom": 1.6}, {"zoom": 0.9}, {"zoom": "x"}, {"anchor": [1.2, 0.5]}, {"anchor": [0.5]}, {"anchor": "giữa"}):
        try:
            RL.framing(bad)
            errs.append(f"framing phải báo lỗi: {bad}")
        except ValueError:
            pass
    chap = "0:00 Intro\n1:05 Layers\n2:40 Cost"
    d2 = fill_chapters(d, job, chap)
    if d2 is None or chapter_lines(d2) != chap.splitlines() or CHAPTERS_MARK in d2:
        errs.append(f"fill_chapters lần 1: {d2!r}")
    d3 = fill_chapters(d2 or "", job, "0:00 Intro\n1:10 Layers\n2:45 Cost")
    if d3 is None or chapter_lines(d3) != ["0:00 Intro", "1:10 Layers", "2:45 Cost"] or d3.count("Chapters:") != 1:
        errs.append(f"fill_chapters dựng lại: {d3!r}")
    if fill_chapters("không có dấu", job, chap) is not None:
        errs.append("fill_chapters phải trả None khi mô tả mất dấu")
    v = visible_bars_16x9({"top": 32, "bottom": 32, "left": 0, "right": 0}, 1920, 1080)
    if not (28 <= v["top"] <= 31):
        errs.append(f"visible_bars_16x9 dải 32 px: {v}")
    v = visible_bars_16x9({"top": 0, "bottom": 0, "left": 240, "right": 240}, 1920, 1080)
    if v["left"] < 200:
        errs.append(f"visible_bars_16x9 pillarbox 4:3: {v}")
    v = visible_bars_16x9({"top": 2, "bottom": 2, "left": 0, "right": 0}, 1920, 1080)
    if v["top"] > 0:
        errs.append(f"visible_bars_16x9 vạch 2 px phải bị cắt: {v}")
    if _ts_sec("1:05") != 65 or _ts_sec("1:02:03") != 3723:
        errs.append("_ts_sec")
    if not _SHORTS.search("abc #shorts") or _SHORTS.search("#ShortsLike"):
        errs.append("_SHORTS regex")
    # sơ đồ vẽ: thứ tự hiện theo lời + kiểm dữ liệu
    words = [{"w": w, "t0": 0.3 * i, "t1": 0.3 * i + 0.25} for i, w in enumerate(
        "It can fly two ways straight at the target called direct attack or up and over called top attack".split())]
    fl = {"type": "flight", "data": {"ground": 86, "nodes": [{"id": "gun", "kind": "launcher", "x": 8, "y": "ground"},
                                                            {"id": "tgt", "kind": "target", "x": 90, "y": "ground"}],
                                     "paths": [{"from": "gun", "to": "tgt", "cue": "direct attack"},
                                               {"from": "gun", "to": "tgt", "shape": "arc", "cue": "top attack"}]}}
    rv = RL.reveal_times(fl, {"words": words, "duration": 6.0}, 7.0)
    if not rv or len(rv) != 4 or not (rv[0] < rv[1] < rv[2] < rv[3]) or abs(rv[2] - (RL.LEAD + 3.0 - 0.25)) > 0.01:
        errs.append(f"diagram_reveal flight: {rv}")
    e2: list[str] = []
    w2: list[str] = []
    _check_graphic("flight", {**fl, "narration": " ".join(w["w"] for w in words),
                              "data": {**fl["data"], "source": "U.S. Army"}}, "t", e2, w2)
    if e2 or w2:
        errs.append(f"_check_diagram flight tốt mà báo: {e2 + w2}")
    bad = {"source": "x", "base": "us", "places": [{"name": "Paris", "lat": 48.85, "lon": 2.35}],
           "rings": [{"at": "Nowhere", "miles": 5}]}
    e2 = []
    _check_graphic("geo", {"type": "geo", "narration": "x", "data": bad}, "t", e2, [])
    if len(e2) != 2:
        errs.append(f"_check_diagram geo sai phải 2 lỗi: {e2}")
    cy = {"source": "x", "phases": [{"name": "At sea", "value": 77, "cue": "77 days"}, {"name": "In port", "value": 35}],
          "alternate": {"items": [{"name": "Blue crew", "color": "blue"}, {"name": "Gold crew", "color": "gold"}]}}
    rv = RL.reveal_times({"type": "cycle", "data": cy}, None, 6.0)
    if not rv or len(rv) != 3 or not (rv[0] < rv[1] < rv[2]):
        errs.append(f"diagram_reveal cycle: {rv}")
    # khuôn cắt im lặng: stat 4 ô (b05 #45) đỏ, 3 ô qua; nhóm map nối liền gộp 5 mũi tên khác nhau đỏ
    st4 = {"type": "stat", "narration": "x", "data": {"big": "4", "source": "x", "rows": [{"value": "1", "label": "a"}] * 4}}
    mp = [{"type": "map", "narration": "x", "data": {"title": "M", "source": "x", "points": [{"kind": "spawn", "x": 10, "y": 10}],
                                                      "arrows": [{"from": [k, 1], "to": [k, 90]} for k in r]}} for r in ((1, 2, 3), (4, 5))]
    kc = khuon_cat([{"title": "c", "scenes": [st4, {**st4, "data": {**st4["data"], "rows": st4["data"]["rows"][:3]}}] + mp}])
    if len(kc) != 2 or "#1 " not in kc[0] or "#3–#4" not in kc[1]:
        errs.append(f"khuon_cat: {kc}")
    if _sheets_from_mp4("x", None, Path("_khong_co")) != [] or SHEET_MP4_COLS * SHEET_MP4_ROWS != 18:
        errs.append("_sheets_from_mp4 không meta phải trả []")
    return errs


# ================================================================ CLI
def _main(argv: list[str]) -> int:
    import argparse

    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="python -m app.pipeline.long_video", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("build", "plan", "render", "thumb"):
        sp = sub.add_parser(name)
        sp.add_argument("wave")
        sp.add_argument("--only", action="append")
        sp.add_argument("--dry-run", action="store_true")
        if name == "build":
            sp.add_argument("--sync-meta", action="store_true")
        if name == "render":
            sp.add_argument("--segment", type=int, action="append")
            sp.add_argument("--all", action="store_true")
            sp.add_argument("--assemble", action="store_true")
            sp.add_argument("--threads", type=int, default=2)
            sp.add_argument("--draft", action="store_true", help="bản nháp từ file wave: không build, không ghi DB")
            sp.add_argument("--cloud", action="store_true", help="dựng trên GitHub (cloud_render_long.yml), tải về")
            sp.add_argument("--wait-min", type=int, default=90)
        if name == "thumb":
            sp.add_argument("--force", action="store_true")
    for name in ("qa", "gate"):
        sp = sub.add_parser(name)
        sp.add_argument("video_id")
        sp.add_argument("--dry-run", action="store_true")
    sp = sub.add_parser("eye")
    sp.add_argument("video_id")
    sp.add_argument("verdict", choices=("pass", "fail"))
    sp.add_argument("--note", default="")
    sp.add_argument("--by", default="Dựng & QA")
    sp.add_argument("--dry-run", action="store_true")
    sub.add_parser("selftest")
    a = ap.parse_args(argv)
    from app import db

    db.init_db()
    try:
        if a.cmd == "selftest":
            errs = selftest()
            print("selftest OK" if not errs else "selftest LỖI:\n  " + "\n  ".join(errs))
            return 1 if errs else 0
        if a.cmd == "build":
            build(a.wave, a.only, a.dry_run, a.sync_meta)
        elif a.cmd == "plan":
            from app import renderer_long as R

            data = load_wave(a.wave)
            for v in select(data, a.only):
                job = build_job(data["wave"], v)
                sc = R.flatten(job)
                segs = R.plan_segments(sc, float(job.get("segment_sec") or R.DEFAULT_SEGMENT_SEC))
                est = sum(R.estimate_dur(s) for s in sc)
                own = sum(R.estimate_dur(s) for s in sc if s["type"] in SELF_MADE)
                log(f"  [{job['id']}] {len(job['chapters'])} chương, {len(flat_scenes(job))} cảnh, ~{est / 60:.1f} phút, "
                    f"tự làm ~{own / max(est, 1):.0%}, {len(segs)} đoạn")
                for k, sg in enumerate(segs):
                    log(f"      đoạn {k}: cảnh {sg[0]}–{sg[-1]} (~{sum(R.estimate_dur(sc[i]) for i in sg):.0f}s)")
        elif a.cmd == "render":
            data = load_wave(a.wave)
            for v in select(data, a.only):
                dj = build_job(data["wave"], v) if a.draft else None
                render(v["id"], a.segment, a.all, a.assemble, a.dry_run, a.threads, draft_job=dj, cloud=a.cloud,
                       wait_min=a.wait_min)
        elif a.cmd == "thumb":
            data = load_wave(a.wave)
            for v in select(data, a.only):
                job = load_job(v["id"]) if job_path(v["id"]).exists() else build_job(data["wave"], v)
                p = make_thumb(job, a.dry_run, a.force)
                if p and not a.dry_run:
                    rec = get_rec(job["id"]) or {}
                    r, y = thumb_check(p, job, rec.get("description") or job["description"])
                    for x in r:
                        log(f"  [{job['id']}] ĐỎ ảnh bìa: {x}")
                    for x in y:
                        log(f"  [{job['id']}] vàng ảnh bìa: {x}")
                    if rec and (rec.get("status") or "") not in ("approved", "published"):
                        from app.pipeline.common import set_fields

                        set_fields(job["id"], thumbnail_path=str(p))
        elif a.cmd == "qa":
            qa(a.video_id, a.dry_run)
        elif a.cmd == "gate":
            g = gate(a.video_id)
            log(f"== {a.video_id}: đạt {g['passed']}/{g['checks']}")
            for f in g["red"]:
                log(f"   ĐỎ   {f['code']}: {f['text']}")
            for f in g["yellow"]:
                log(f"   vàng {f['code']}: {f['text']}")
            return 1 if g["red"] else 0
        elif a.cmd == "eye":
            eye(a.video_id, a.verdict, a.note, a.by, a.dry_run)
    except PipelineError as e:
        log(f"LỖI: {e}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))

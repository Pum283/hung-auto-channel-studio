"""Bộ dựng video NGANG 16:9 — engine "long_16x9_v1" (Quản lý 23/12/2026, Giám đốc duyệt làm video ngang).

RIÊNG với bộ dựng Short (app/renderer_v9.py + app/overlay_v9_viral.html): không sửa và không đổi hành vi của chúng.
Chỉ dùng lại các hàm tiện ích: giọng đọc edge-tts (app/audio.py), tìm trình duyệt (app/motion_renderer.py), câu miễn
trừ Proxima Beta (app/renderer_v9.disclaimer_cfg). Không ghi DB: phần đăng ký video/QA thuộc bước pipeline riêng.

Video ra: 1920x1080, 30 hình/giây, H.264 + AAC 48 kHz. Mỗi cảnh là một trong:
  clip     — clip 16:9 nguyên khung (phủ kín + trôi rất nhẹ), nhãn nguồn góc trên trái
  stat     — bảng số toàn màn hình (số lớn đếm lên + tối đa 3 ô phụ)
  compare  — sơ đồ so sánh dạng thanh toàn màn hình (2–5 mục, 1 thước đo)
  quote    — thẻ trích dẫn (≤ 140 ký tự, người nói, nguồn)
  timeline — mốc thời gian (2–6 mốc trên một trục, sáng 1 mốc "focus")
  layers   — sơ đồ lớp: 2–5 vòng bán nguyệt quanh mục tiêu cần bảo vệ, sáng vòng "on"
  table    — bảng 2–4 cột × 1–6 dòng, dòng hiện dần theo lời ("reveal": all | step | cue)
  map      — sơ đồ tự vẽ theo tọa độ 0–100 (khu = chữ, điểm = biểu tượng theo loại, mũi tên, cột chú thích);
             không đồ lại ảnh bản đồ. Các cảnh map liền nhau cùng tiêu đề + khu: nền đứng yên, chỉ đổi điểm sáng
  flight   — sơ đồ nhìn ngang: nút = biểu tượng vật (bệ phóng, mục tiêu, máy bay, tàu ngầm…), đường bay thẳng / vọt
             lên rồi lao xuống / cong / dây kéo / sóng, vẽ dần theo lời; mặt đất, mặt biển tùy chọn
  geo      — bản đồ đơn giản tự vẽ: viền 48 bang Mỹ giản lược (base "us", vĩ độ/kinh độ) hoặc khung trống 0–100
             (base "none"); chấm địa điểm, đường nối, vòng tầm với (có thể có vật bay vòng)
  cycle    — thanh chu kỳ / giai đoạn: độ dài theo số, lặp n lần, dải luân phiên (vd. kíp Blue / Gold)
             (ba loại trên luôn ghi "Illustrative, not to scale" ở góc dưới phải, data.note đổi chữ)
  chapter  — thẻ chương (tự chèn ở đầu mỗi chương, trừ chương có "card": false)
Bản NHÁP (job["draft"]): cảnh quay THIẾU clip được dựng thành thẻ "CLIP THIẾU" + ghi chú, góc phải có nhãn BẢN NHÁP.
Cảnh clip có thể kèm "caption": một dòng chữ lớn + dòng phụ + nguồn nhỏ (thẻ góc dưới trái, hiện lúc "at" giây hoặc
khi lời đọc tới từ "cue"). Hai cảnh đồ họa liền nhau cùng nhóm (stat cùng kicker, layers cùng danh sách lớp, table cùng
tiêu đề + cột, timeline cùng tiêu đề + mốc) được nối liền: phần giống nhau đứng yên, chỉ phần mới chuyển động.
Phụ đề đáy khung từ mốc từng từ của edge-tts. Nhạc nền nhỏ (ambient), tự hạ khi có lời, phủ SAU KHI ghép.

Dựng theo ĐOẠN vì mỗi lượt GitHub giới hạn 25 phút: plan_segments() chia các cảnh liền nhau thành đoạn ≤ segment_sec
(mặc định 75 s ước lượng); render_segment() dựng 1 đoạn thành mp4 hoàn chỉnh (hình + lời); assemble() ghép các đoạn
(-c copy), phủ nhạc nền liền mạch và viết mốc chương cho mô tả.

Chạy tay:
  python -m app.renderer_long <job.json> --segment 0 --out <thư mục>        (dựng 1 đoạn)
  python -m app.renderer_long <job.json> --all --out <thư mục>              (dựng mọi đoạn + ghép)
  python -m app.renderer_long <job.json> --plan                             (in kế hoạch đoạn, không dựng)
Tùy chọn: --threads 2 (mặc định), --sample (gắn nhãn SAMPLE), --overlay-fps 30.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ENGINE = "long_16x9_v1"
W, H, FPS = 1920, 1080, 30
OVERLAY_PATH = Path(__file__).with_name("overlay_long.html")

DEFAULT_RATE = "+12%"          # Short dùng +44%; video dài đọc chậm hơn cho dễ nghe
DEFAULT_BGM_VOLUME = 0.10      # nhạc nền nhỏ; lúc có lời còn hạ thêm (sidechain)
DEFAULT_BGM = "ambient_long_gen_v1.wav"   # assets/bgm/, tự sinh bằng scripts/sinh_nhac_nen_ambient.py (rõ nguồn gốc)
DEFAULT_SEGMENT_SEC = 75.0
CHAPTER_CARD_SEC = 2.4
LEAD, TAIL = 0.15, 0.45        # lặng trước/sau lời trong mỗi cảnh
END_TAIL = 1.0                 # lặng sau câu cuối của CẢ bài (Quản lý 25/12: đuôi a02/b02 chỉ 0,46 s)
MIN_DUR = {"clip": 3.0, "stat": 4.5, "compare": 5.0, "quote": 5.0, "timeline": 5.0, "layers": 4.5, "table": 5.0,
           "map": 5.0, "flight": 5.0, "geo": 5.0, "cycle": 5.0, "chapter": CHAPTER_CARD_SEC}
WORDS_PER_SEC = 2.6            # ước lượng trước TTS (≈ en +12 %, vi chậm hơn chút) — chỉ để chia đoạn
CAP_MAX_WORDS, CAP_MAX_CHARS = 8, 44
SCENE_TYPES = ("clip", "stat", "compare", "quote", "timeline", "layers", "table", "map", "flight", "geo", "cycle")
# sơ đồ vẽ (đường bay / bản đồ đơn giản / thanh chu kỳ): biểu tượng, màu, kiểu đường — xem GLYPH, TONE trong overlay
DIAGRAM_TYPES = ("flight", "geo", "cycle")
DIAGRAM_KINDS = ("launcher", "target", "tank", "aircraft", "sub", "ship", "squad", "drone", "base", "port", "station",
                 "gun", "catapult", "dot")
DIAGRAM_TONES = ("accent", "gold", "blue", "white", "green", "red", "orange", "grey", "navy", "slate")
FLIGHT_SHAPES = ("straight", "arc", "curve", "wire", "wave")
GEO_BASES = ("us", "none")
# loại điểm trên sơ đồ map (mỗi loại 1 biểu tượng + màu cố định, xem KIND trong overlay_long.html); viết "[[fixed]]"…
# trong ô bảng / bảng số / mốc thời gian để chèn đúng biểu tượng đó
MAP_KINDS = ("fixed", "conditional", "lever", "random", "paid", "elevator", "mission", "boss", "spawn")


def _root() -> Path:
    from app.audio import PROJECT_ROOT

    return Path(PROJECT_ROOT)


def _ffmpeg() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def _run(cmd: list[str], what: str) -> None:
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg lỗi ({what}): {r.stderr.decode('utf-8', 'ignore')[-1200:]}")


# ---------------------------------------------------------------- kế hoạch cảnh / đoạn
def flatten(job: dict) -> list[dict]:
    """Danh sách cảnh phẳng theo thứ tự, có số chương; tự chèn thẻ chương ở đầu mỗi chương (trừ "card": false).
    Ảnh nền chương (chapters[].nen + nen_credit) chép vào thẻ chương và các cảnh đồ họa chữ của chương (NEN_TYPES);
    cảnh tự ghi "nen" (kể cả "" để tắt) thì giữ của cảnh."""
    out: list[dict] = []
    chapters = job.get("chapters") or []
    for ci, ch in enumerate(chapters, 1):
        title = str(ch.get("title") or f"Chapter {ci}")
        nen = {"nen": str(ch.get("nen") or "").strip(), "nen_credit": str(ch.get("nen_credit") or "").strip()}
        if ch.get("card", True):
            out.append({"type": "chapter", "chapter_no": ci, "chapter_title": title, "narration": "",
                        "dur": float(ch.get("card_sec") or CHAPTER_CARD_SEC), **(nen if nen["nen"] else {})})
        for sc in ch.get("scenes") or []:
            s = dict(sc)
            s.setdefault("type", "clip")
            if s["type"] not in SCENE_TYPES:
                raise ValueError(f"chương {ci}: loại cảnh lạ {s['type']!r} (chỉ {', '.join(SCENE_TYPES)})")
            s["chapter_no"], s["chapter_title"] = ci, title
            if nen["nen"] and s["type"] in NEN_TYPES and "nen" not in s:
                s.update(nen)
            out.append(s)
    for i, s in enumerate(out):
        s["idx"] = i
    return out


def estimate_dur(s: dict) -> float:
    if s.get("dur"):
        return float(s["dur"])
    words = len(str(s.get("narration") or "").split())
    return max(MIN_DUR.get(s["type"], 3.0), LEAD + words / WORDS_PER_SEC + TAIL)


def plan_segments(scenes: list[dict], segment_sec: float = DEFAULT_SEGMENT_SEC) -> list[list[int]]:
    """Chia cảnh liền nhau thành đoạn ≤ segment_sec (ước lượng); thẻ chương luôn đi cùng cảnh sau nó."""
    segs: list[list[int]] = []
    cur: list[int] = []
    acc = 0.0
    for s in scenes:
        d = estimate_dur(s)
        glue = bool(cur) and scenes[cur[-1]]["type"] == "chapter"
        if cur and acc + d > segment_sec and not glue:
            segs.append(cur)
            cur, acc = [], 0.0
        cur.append(s["idx"])
        acc += d
    if cur:
        segs.append(cur)
    return segs


# ---------------------------------------------------------------- giọng đọc + phụ đề
TTS_WAITS = (3, 8, 15, 30, 45, 60)     # giây nghỉ giữa các lần thử edge-tts (chập chờn 23/12: lỗi 3 lần liền trong 30 s)
# Giọng nạp sẵn đi cùng job lên cloud (Quản lý 24/12): assets/tts_long/<id>/tts_<khóa>.mp3 + tts_<khóa>.json; json ghi TÊN
# tệp mp3, đường dẫn tính theo vị trí json. Bài tiếng Việt trên GitHub Actions CHỈ dùng giọng nạp sẵn (thiếu → dừng).
TTS_SEED_DIR = "assets/tts_long"
TTS_SEED_ONLY_LANGS = ("vi",)


def tts_key(text: str, voice: str, rate: str) -> str:
    return hashlib.sha1(f"{voice}|{rate}|{text}".encode("utf-8")).hexdigest()[:16]


def tts_seed_dir(vid: str) -> Path:
    return _root() / TTS_SEED_DIR / vid


def _seed_tts(key: str, seed: Path | None) -> dict | None:
    """Câu nạp sẵn trong thư mục seed; None = không có hoặc không dùng được (không phải edge-tts / không phải mp3)."""
    if seed is None:
        return None
    meta = seed / f"tts_{key}.json"
    if not meta.is_file():
        return None
    try:
        d = json.loads(meta.read_text(encoding="utf-8"))
        dur = float(d.get("duration") or 0)
    except (OSError, ValueError, TypeError):
        return None
    mp3 = seed / Path(str(d.get("audio") or "").replace("\\", "/")).name
    if d.get("engine") != "edge" or mp3.suffix.lower() != ".mp3" or not mp3.is_file() or dur <= 0.05:
        return None
    return {**d, "audio": str(mp3), "duration": dur}


def _known_tts(text: str, voice: str, rate: str, cache: Path, seed: Path | None) -> dict | None:
    """Giọng ĐÃ có (đệm dựng hoặc nạp sẵn) của câu, không bao giờ đọc mới; None nếu chưa có."""
    key = tts_key(text, voice, rate)
    meta = cache / f"tts_{key}.json"
    if meta.exists():
        try:
            d = json.loads(meta.read_text(encoding="utf-8"))
            if Path(d["audio"]).exists() and Path(d["audio"]).suffix.lower() == ".mp3" and d.get("engine") == "edge":
                return d
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return _seed_tts(key, seed)


def scene_dur(s: dict, tts: dict | None) -> float:
    """Thời lượng cảnh khi dựng (giây): dur khai sẵn, hoặc lời + đệm; sơ đồ vẽ chờ nét cuối xong + 0,5 s."""
    dur = float(s.get("dur") or 0) or max(MIN_DUR.get(s["type"], 3.0), LEAD + (tts["duration"] if tts else 0.0) + TAIL)
    if s["type"] in DIAGRAM_TYPES and not s.get("dur"):     # sơ đồ vẽ: chờ nét cuối vẽ xong + 0,5 s
        dur = max(dur, round(diagram_end(s, reveal_times(s, tts, dur + 30.0)) + 0.5, 3))
    return dur


def chapter_elapsed(scenes: list[dict], i0: int, voice: str, rate: str, cache: Path, seed: Path | None) -> float:
    """Giây của chương scenes[i0] đã trôi trước cảnh i0 (các cảnh cùng chương ở đoạn trước). Dùng giọng có sẵn; câu chưa có
    giọng thì ước theo số từ (chỉ lệch pha trôi nền một chút, không ảnh hưởng thời lượng dựng)."""
    ch, tot = scenes[i0]["chapter_no"], 0.0
    for s in scenes[:i0]:
        if s["chapter_no"] != ch:
            continue
        narr = str(s.get("narration") or "").strip()
        tts = _known_tts(narr, voice, rate, cache, seed) if narr else None
        tot += scene_dur(s, tts) if (tts or not narr) else estimate_dur(s)
    return tot


def _tts(text: str, voice: str, rate: str, cache: Path, seed: Path | None = None, seed_only: bool = False) -> dict:
    """edge-tts, lưu đệm theo nội dung để dựng lại không đọc lại. KHÔNG BAO GIỜ đọc bằng giọng SAPI của Windows
    (app.audio.synthesize_speech tự chuyển sang SAPI khi edge-tts lỗi 5 lần — sai giọng mà không ai biết, Biên kịch báo
    23/12): gọi thẳng edge-tts, thử lại 7 lần với thời gian nghỉ tăng dần (~2,7 phút), vẫn lỗi thì DỪNG dựng và báo."""
    import asyncio
    import time

    from app.audio import _synthesize_edge_async, probe_duration_ffmpeg

    key = tts_key(text, voice, rate)
    meta = cache / f"tts_{key}.json"
    if meta.exists():
        d = json.loads(meta.read_text(encoding="utf-8"))
        if Path(d["audio"]).exists() and Path(d["audio"]).suffix.lower() == ".mp3" and d.get("engine") == "edge":
            return d
    sd = _seed_tts(key, seed)
    if sd is not None:
        return sd
    if seed_only:
        raise RuntimeError(f"thiếu giọng nạp sẵn {TTS_SEED_DIR}/<id>/tts_{key}.json — bài này không tự đọc trên cloud, "
                           f"dừng dựng; câu: {text[:60]!r}")
    cache.mkdir(parents=True, exist_ok=True)
    mp3 = cache / f"tts_{key}.mp3"
    err: Exception | None = None
    for k in range(len(TTS_WAITS) + 1):
        try:
            words = asyncio.run(_synthesize_edge_async(text, mp3, voice=voice, rate=rate))
            if not mp3.exists() or mp3.stat().st_size < 100:
                raise RuntimeError("edge-tts trả tệp rỗng")
            if not words:
                raise RuntimeError("edge-tts không trả mốc từ (WordBoundary)")
            err = None
            break
        except Exception as e:      # mạng chập chờn: ConnectionClosedBeforeAudio, 403, timeout…
            err = e
            if k < len(TTS_WAITS):
                time.sleep(TTS_WAITS[k])
    if err is not None:
        raise RuntimeError(f"edge-tts lỗi sau {len(TTS_WAITS) + 1} lần (giọng {voice}): {str(err)[:160]} — dừng dựng, "
                           f"KHÔNG đọc bằng giọng SAPI. Chạy lại sau; câu: {text[:60]!r}") from err
    dur = probe_duration_ffmpeg(_ffmpeg(), mp3)
    if dur <= 0.05:
        raise RuntimeError(f"tệp giọng đọc hỏng ({mp3.name}), câu: {text[:60]!r}")
    d = {"audio": str(mp3), "duration": float(dur), "engine": "edge", "voice": voice, "rate": rate,
         "words": [{"w": w.text, "t0": float(w.start), "t1": float(w.end)} for w in words]}
    meta.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return d


_ABBR = re.compile(r"(?i)(?:[a-z]\.){2,}|(?:mr|mrs|ms|dr|gen|lt|col|sgt|capt|maj|adm|cmdr|vs|st|jr|sr|inc|co|corp|"
                   r"approx|est|ft|lb|lbs|mph|tp|q)\.")


def captions(text: str, words: list[dict], t_base: float) -> list[dict]:
    """Cụm phụ đề ≤ CAP_MAX_WORDS từ / ≤ CAP_MAX_CHARS ký tự. edge-tts trả từ KHÔNG có dấu câu → khớp lại với lời thoại
    (cùng số từ thì lấy chữ của lời thoại, ngắt sau . ? ! … và ưu tiên sau dấu phẩy); lệch số từ thì ngắt theo chỗ ngừng."""
    if not words:
        return []
    toks = str(text or "").split()
    # edge-tts hay gộp vài từ vào 1 mốc ("in 2019", "831 million dollars") → tách lại từng từ, chia thời gian theo số ký
    # tự, để khớp đúng số từ của lời thoại (khớp thì giữ được dấu câu và ngắt câu đúng chỗ)
    expanded = []
    for w in words:
        parts = str(w["w"]).split() or [str(w["w"])]
        n_ch = sum(len(p) for p in parts) or 1
        t, span = w["t0"], max(0.0, w["t1"] - w["t0"])
        for part in parts:
            d = span * len(part) / n_ch
            expanded.append({"w": part, "t0": t, "t1": t + d})
            t += d
    if len(expanded) == len(toks) and len(words) != len(toks):
        words = expanded
    aligned = len(toks) == len(words)
    items = []
    for k, w in enumerate(words):
        shown = toks[k] if aligned else w["w"]
        abbr = bool(_ABBR.fullmatch(shown.strip("\"'()[]")))
        items.append({"w": shown, "t0": t_base + w["t0"], "t1": t_base + w["t1"],
                      "end": aligned and not abbr and bool(re.search(r"[.?!…]['\")\]]*$", shown)),
                      "comma": aligned and bool(re.search(r"[,;:—–]['\")\]]*$", shown))})
    caps: list[dict] = []
    cur: list[dict] = []

    def flush() -> None:
        if cur:
            caps.append({"t0": cur[0]["t0"], "t1": cur[-1]["t1"] + 0.25,
                         "words": [{"w": x["w"], "t0": x["t0"], "t1": x["t1"]} for x in cur]})
            cur.clear()

    def left_in_sentence(k: int) -> int:     # số từ còn lại tới hết câu, tính cả từ k
        n = 0
        for x in items[k:]:
            n += 1
            if x["end"]:
                break
        return n

    for k, it in enumerate(items):
        if cur:
            chars = sum(len(x["w"]) + 1 for x in cur) + len(it["w"])
            gap = it["t0"] - cur[-1]["t1"]
            prev = cur[-1]
            over = len(cur) >= CAP_MAX_WORDS or chars > CAP_MAX_CHARS
            rest = left_in_sentence(k) if aligned else 99
            tail_rest = sum(len(x["w"]) + 1 for x in items[k:k + rest])
            # không để lẻ 1–2 từ cuối câu thành cụm riêng ("of space.") nếu nối vào vẫn vừa 2 dòng
            if over and rest <= 2 and len(cur) + rest <= CAP_MAX_WORDS + 2 and chars - len(it["w"]) + tail_rest <= CAP_MAX_CHARS + 14:
                over = False
            if prev["end"] or over or gap > 0.35 or (prev["comma"] and len(cur) >= 3):
                flush()
        cur.append(it)
    flush()
    for a, b in zip(caps, caps[1:]):           # không chồng lên cụm sau
        a["t1"] = min(a["t1"], b["t0"])
    return caps


# ---------------------------------------------------------------- hiện dần theo lời + nối cảnh
def _norm(w: str) -> str:
    return re.sub(r"[^\w]+", "", str(w or "").lower())


def cue_time(words: list[dict], cue: str, start: int = 0) -> tuple[float, int] | None:
    """Mốc (giây trong lời) của từ/cụm "cue" đầu tiên từ vị trí start; None nếu lời không có. So khớp bỏ dấu câu, cụm
    nhiều từ phải khớp liền nhau; từ của edge-tts có thể dính gạch nối ("20-kilowatt") nên so cả dạng bỏ gạch."""
    toks = [_norm(x) for x in str(cue or "").replace("-", " ").split() if _norm(x)]
    if not toks:
        return None
    flat: list[tuple[str, int]] = []
    for i, w in enumerate(words):
        for part in str(w.get("w") or "").replace("-", " ").split():
            if _norm(part):
                flat.append((_norm(part), i))
    for j in range(len(flat) - len(toks) + 1):
        if flat[j][1] < start:
            continue
        if all(flat[j + q][0] == toks[q] for q in range(len(toks))):
            i = flat[j][1]
            return float(words[i]["t0"]), i
    return None


def _items_of(s: dict) -> list:
    d = s.get("data") or {}
    if s["type"] == "table":
        return list(d.get("rows") or [])
    if s["type"] == "timeline":
        return list(d.get("items") or [])
    if s["type"] == "map":
        return list(d.get("points") or [])
    if s["type"] in DIAGRAM_TYPES:
        return [x for _, x in _diagram_parts(s)]
    return []


def _item_cue(s: dict, k: int, item: Any) -> str:
    if isinstance(item, dict) and item.get("cue"):
        return str(item["cue"])
    cues = (s.get("data") or {}).get("cues") or []
    return str(cues[k]) if k < len(cues) and cues[k] else ""


def table_pre(s: dict, link: dict | None) -> int:
    """Số hàng bảng đã hiện ở cảnh trước (bảng nối tiếp) — ĐÚNG như overlay: cont ? min(upto, prev_shown) : 0."""
    if s.get("type") != "table" or not link or not link.get("cont"):
        return 0
    d = s.get("data") or {}
    n = len(d.get("rows") or [])
    upto = min(n, int(d.get("upto") or n)) if str(d.get("upto") or "").strip() else n
    return max(0, min(upto, int(link.get("prev_shown") or 0)))


def reveal_times(s: dict, tts: dict | None, dur: float, pre: int = 0) -> list[float] | None:
    """Giây (tính từ đầu cảnh) mà từng dòng bảng / mốc thời gian hiện ra. None = hiện nhanh liền nhau lúc mở cảnh.
    reveal "step": rải đều trong lời; "cue" (hoặc dòng nào có cue): hiện đúng lúc lời đọc tới từ đó.
    25/12 (QA 1: a02 12 hàng trễ 1–3,8 s so với lời):
      - pre (bảng nối tiếp, table_pre): pre hàng đầu đã hiện ở cảnh trước → 0,0 (overlay vẽ sẵn từ đầu cảnh), không chiếm
        mốc rải đều, không dò cue, không đẩy hàng sau; mốc rải đều chia cho các hàng còn lại (pre = 0: y như cũ);
      - hàng không có cue (hoặc cue không thấy trong lời) không được muộn hơn hàng CÓ cue kế sau trừ 0,3 s — trước đây mốc rải
        đều của nó muộn hơn rồi max(cue, last + 0,3) đẩy hàng có cue ra sau lời (#47 "Polaris" đọc 1,00 s, hiện 2,27 s)."""
    if s["type"] in DIAGRAM_TYPES:
        return diagram_reveal(s, tts, dur)
    items = _items_of(s)
    d = s.get("data") or {}
    mode = str(d.get("reveal") or "").lower()
    has_cue = any(_item_cue(s, k, x) for k, x in enumerate(items))
    if not items or (mode in ("", "all") and not has_cue):
        return None
    pre = max(0, min(int(pre or 0), len(items)))
    speak = (tts or {}).get("duration") or max(1.0, dur - LEAD - TAIL)
    a, b = LEAD + 0.15, LEAD + speak * 0.8
    nn = len(items) - pre
    step = [0.0] * pre + [a + (b - a) * (k - pre) / max(1, nn - 1) if nn > 1 else a for k in range(pre, len(items))]
    words = (tts or {}).get("words") or []
    cue_at: dict[int, float] = {}                      # mốc lời của hàng có cue (dò lần lượt như cũ, bỏ hàng mang sang)
    pos = 0
    for k, x in enumerate(items):
        cue = _item_cue(s, k, x) if k >= pre and (mode == "cue" or has_cue) else ""
        if cue and words:
            hit = cue_time(words, cue, pos)
            if hit:
                cue_at[k], pos = LEAD + hit[0], hit[1] + 1
    n = len(items)
    tt: list[float] = [0.0] * n                        # hàng mang sang (k < pre): 0,0 — hiện sẵn, không đụng last
    last: float | None = None
    k = pre
    while k < n:
        if k in cue_at:                                # hàng có cue: đúng lúc đọc (cách hàng trước ≥ 0,3 s như cũ)
            tt[k] = cue_at[k] if last is None else max(cue_at[k], last + 0.3)
            last, k = tt[k], k + 1
            continue
        e = k                                          # đoạn hàng không cue k..e-1, sau nó là hàng có cue e (nếu có)
        while e < n and e not in cue_at:
            e += 1
        L, lo = e - k, (0.0 if last is None else last + 0.3)
        if e < n and lo + 0.3 * (L - 1) > cue_at[e] - 0.3:   # không đủ chỗ trước hàng có cue: nén nhịp, không dưới 0
            g = max(0.1, (cue_at[e] - lo) / L) if cue_at[e] > lo else 0.1
            for i in range(L):
                tt[k + i] = lo + g * i
            tt[e] = max(cue_at[e], tt[e - 1] + min(0.3, g))
            last, k = tt[e], e + 1
            continue
        for i in range(L):                             # mốc rải đều, trễ nhất là hàng có cue kế sau − 0,3 s / hàng
            t_i = max(step[k + i], lo if i == 0 else tt[k + i - 1] + 0.3)
            if e < n:
                t_i = min(t_i, cue_at[e] - 0.3 * (L - i))
            tt[k + i] = t_i
        last, k = tt[e - 1], e
    return [round(min(x, max(0.0, dur - 0.6)), 3) if j >= pre else 0.0 for j, x in enumerate(tt)]


# ---------------------------------------------------------------- sơ đồ vẽ: flight / geo / cycle
def _diagram_parts(s: dict) -> list[tuple[str, Any]]:
    """Các phần hiện dần của sơ đồ vẽ, ĐÚNG thứ tự overlay đọc s.reveal: flight nodes + paths; geo places + links +
    rings; cycle phases (+ alternate)."""
    d = s.get("data") or {}
    t = s["type"]
    if t == "flight":
        return [("node", x) for x in (d.get("nodes") or [])[:8]] + [("path", x) for x in (d.get("paths") or [])[:6]]
    if t == "geo":
        return ([("place", x) for x in (d.get("places") or [])[:12]] + [("link", x) for x in (d.get("links") or [])[:6]]
                + [("ring", x) for x in (d.get("rings") or [])[:3]])
    if t == "cycle":
        out = [("phase", x) for x in (d.get("phases") or [])[:5]]
        alt = d.get("alternate")
        if isinstance(alt, dict) and alt.get("items"):
            out.append(("alternate", alt))
        return out
    return []


def _part_id(kind: str, x: Any, k: int) -> str:
    if kind == "node":
        return str(x.get("id") if isinstance(x, dict) and x.get("id") is not None else k + 1)
    if kind == "place" and isinstance(x, dict):
        return str(x.get("id") if x.get("id") is not None else x.get("name") or "")
    return ""


FLIGHT_DRAW = {"arc": 1.3, "wave": 1.1, "wire": 1.0}      # giây vẽ một đường (khớp overlay buildFlight)


def _draw_sec(kind: str, x: Any) -> float:
    if kind == "link":
        return 0.9
    if kind == "ring":
        return 1.0
    d = x.get("draw") if isinstance(x, dict) else None
    try:
        v = float(d) if d not in (None, "") else FLIGHT_DRAW.get(str((x or {}).get("shape") or ""), 0.9)
    except (TypeError, ValueError):
        v = 0.9
    return min(3.0, max(0.3, v))


def diagram_end(s: dict, reveal: list[float] | None) -> float:
    """Giây (từ đầu cảnh) mà hoạt ảnh cuối cùng của sơ đồ vẽ xong — renderer kéo dài cảnh tới đây + 0,5 s.
    Khớp hằng số trong overlay_long.html (drawFlight / drawGeo / drawCycle); vật bay vòng (orbit) không tính."""
    parts = _diagram_parts(s)
    R = list(reveal or [])
    if not parts or len(R) < len(parts):
        return 0.0
    if s["type"] != "cycle":
        tail = {"node": 0.5, "place": 0.75, "link": 1.0, "ring": 1.3}
        return max(R[k] + (_draw_sec(kind, x) + 0.45 if kind == "path" else tail.get(kind, 0.5))
                   for k, (kind, x) in enumerate(parts))
    d = s.get("data") or {}
    tph = [R[k] for k, (kind, _) in enumerate(parts) if kind == "phase"]
    n = len(tph)
    alt = parts[-1][1] if parts[-1][0] == "alternate" else None
    try:
        rep = int(round(float(d.get("repeat") or (len(alt.get("items") or []) if alt else 1))))
    except (TypeError, ValueError):
        rep = 1
    rep = min(4, max(1, rep))
    t_alt = R[n] if alt else tph[-1] + 0.7
    ts = tph + [t_alt + 0.25 + 0.4 * i for i in range(n * (rep - 1))]
    end = max(t + 0.6 for t in ts)
    if alt:
        try:
            on = min(n, max(1, int(alt.get("on") or 1))) - 1
        except (TypeError, ValueError):
            on = 0
        tb = [t_alt] + [max(t_alt, ts[r * n + on] + 0.35) for r in range(1, rep)]
        end = max(end, max(tb) + 0.4)
    if rep > 1 and d.get("loop") is not False:
        tl = max(ts + (tb if alt else [0.0])) + 0.7
        end = max(end, tl + 0.95)
    return end


def diagram_reveal(s: dict, tts: dict | None, dur: float) -> list[float] | None:
    """Giây (từ đầu cảnh) mà từng phần sơ đồ vẽ hiện ra, theo thứ tự _diagram_parts.
    Có "cue" → đúng lúc lời đọc tới từ đó (tìm từ đầu lời, không cần theo thứ tự). Không cue: nút / địa điểm hiện liền
    nhau lúc mở cảnh; đường / vòng / giai đoạn rải đều trong lời theo thứ tự viết. data.reveal "all" = hiện hết lúc mở
    cảnh. Đường hiện sau nút nó xuất phát; đường nối tiếp (from = đúng điểm to của đường trước) hiện sau đường đó;
    nhóm "alternate" của cycle hiện sau giai đoạn cuối."""
    parts = _diagram_parts(s)
    if not parts:
        return None
    d = s.get("data") or {}
    words = (tts or {}).get("words") or []
    speak = (tts or {}).get("duration") or max(1.0, dur - LEAD - TAIL)
    hi = max(0.0, dur - 0.6)
    lead_kinds = ("node", "place")
    if str(d.get("reveal") or "").lower() == "all":
        return [round(min(0.45 + 0.12 * k, hi), 3) for k in range(len(parts))]
    out: list[float | None] = [None] * len(parts)
    for k, (kind, x) in enumerate(parts):
        cue = str(x.get("cue") or "").strip() if isinstance(x, dict) else ""
        if cue and words:
            hit = cue_time(words, cue)
            if hit:     # nét vẽ dần (đường, vòng, đoạn) bắt đầu sớm 0,25 s: vẽ đúng lúc đang đọc từ đó
                out[k] = max(0.3, LEAD + hit[0] - (0.25 if kind not in lead_kinds else 0.0))
    us_map = s["type"] == "geo" and str(d.get("base") or "us").lower() == "us"
    lead = [k for k, (kind, _) in enumerate(parts) if kind in lead_kinds]
    for j, k in enumerate(lead):
        if out[k] is None:      # bản đồ Mỹ: địa điểm hiện sau khi viền vẽ xong (~1 s)
            out[k] = (1.0 + 0.2 * j) if us_map else (0.45 + 0.15 * j)
    rest = [k for k, (kind, _) in enumerate(parts) if kind not in lead_kinds]
    a = LEAD + 0.15 + (0.5 if lead else 0.0)
    if us_map and lead:
        a = max(a, 1.2 + 0.2 * len(lead))
    b = max(a, LEAD + speak * 0.8)
    free = [k for k in rest if out[k] is None]
    prev = -1.0
    for k in rest:
        if out[k] is None:
            j = free.index(k)
            out[k] = max(a + (b - a) * j / max(1, len(free) - 1) if len(free) > 1 else a, prev + 0.3)
        prev = out[k]
    # thứ tự bắt buộc
    ids = {_part_id(kind, x, k): k for k, (kind, x) in enumerate(parts) if kind in lead_kinds}
    last_end: dict[str, float] = {}
    for k, (kind, x) in enumerate(parts):
        if not isinstance(x, dict):
            continue
        if kind in ("path", "link"):
            src, dst = x.get("from"), x.get("to")
            if not isinstance(src, list) and str(src) in ids:
                out[k] = max(out[k], out[ids[str(src)]] + 0.3)
            if isinstance(src, list) and json.dumps(src) in last_end:
                out[k] = max(out[k], last_end[json.dumps(src)])
            draw = _draw_sec(kind, x)
            if isinstance(dst, list):
                last_end[json.dumps(dst)] = out[k] + draw * 0.8
            elif str(dst) in ids and out[ids[str(dst)]] > out[k] + draw * 0.7:
                out[ids[str(dst)]] = round(out[k] + draw * 0.7, 3)   # đích phải hiện trước khi đường tới
        elif kind == "ring" and not isinstance(x.get("at"), list) and str(x.get("at")) in ids:
            out[k] = max(out[k], out[ids[str(x["at"])]] + 0.3)
        elif kind == "alternate":
            ph = [out[q] for q, (kd, _) in enumerate(parts) if kd == "phase"]
            if ph:
                out[k] = max(out[k], max(ph) + 0.3)
    res: list[float] = []
    seen: dict[float, int] = {}
    for t in out:
        t = round(float(t), 3)
        n = seen.get(t, 0)              # nhiều phần cùng cue → lệch nhau 0,15 s
        seen[t] = n + 1
        res.append(round(min(t + 0.15 * n, hi), 3))
    return res


def caption_card(s: dict, tts: dict | None) -> dict | None:
    """Thẻ chữ trên cảnh quay: {"text","sub","source","at"} — "caption" là chuỗi hoặc dict (text/sub/source/at/cue)."""
    c = s.get("caption")
    if not c or s["type"] != "clip":
        return None
    c = {"text": c} if isinstance(c, str) else dict(c)
    at = float(c.get("at") if c.get("at") is not None else 0.5)
    if c.get("cue") and tts:
        hit = cue_time(tts.get("words") or [], str(c["cue"]))
        if hit:
            at = LEAD + hit[0]
    return {"text": str(c.get("text") or ""), "sub": str(c.get("sub") or ""), "source": str(c.get("source") or ""),
            "at": round(at, 3)}


def group_key(s: dict) -> tuple | None:
    """Khóa nhóm để nối liền hai cảnh đồ họa kề nhau (None = không nối)."""
    d = s.get("data") or {}
    if s["type"] == "stat" and str(d.get("kicker") or "").strip():
        return ("stat", str(d["kicker"]).strip().lower())
    if s["type"] == "layers":
        return ("layers", tuple(str((x.get("name") if isinstance(x, dict) else x) or "") for x in d.get("layers") or []))
    if s["type"] == "table":
        return ("table", str(d.get("title") or ""), tuple(str(c) for c in d.get("columns") or []))
    if s["type"] == "timeline":
        return ("timeline", str(d.get("title") or ""), tuple(str((x or {}).get("when") or "") for x in d.get("items") or []))
    if s["type"] == "map":            # cùng tiêu đề + cùng các khu (tên, tọa độ) + cùng khung/nền → nền đứng yên
        zones = tuple((str(z.get("name") or ""), float(z.get("x") or 0), float(z.get("y") or 0))
                      for z in d.get("zones") or [] if isinstance(z, dict))
        return ("map", str(d.get("title") or ""), zones, str(d.get("aspect") or ""), str(d.get("bg") or ""))
    return None


def _map_key(p: dict) -> tuple:
    return (str(p.get("kind") or ""), float(p.get("x") or 0), float(p.get("y") or 0), str(p.get("label") or ""))


NEN_TYPES = ("chapter", "stat", "compare", "quote", "timeline", "layers", "table")   # cảnh nhận ảnh nền chương
NEN_ZOOM = 1.10                 # ảnh nền chương phóng 110 % để có chỗ trôi
NEN_PERIOD = (47.0, 61.0)       # chu kỳ trôi ngang / dọc (giây) — rất chậm, không cùng nhịp để khỏi đi đường thẳng


def nen_path(s: dict) -> str:
    """Ảnh nền chương của cảnh (đường dẫn trong dự án): chỉ thẻ chương + cảnh đồ họa chữ; map/geo/sơ đồ giữ nền riêng."""
    return str(s.get("nen") or "").strip() if s.get("type") in NEN_TYPES else ""


def row_imgs(s: dict) -> list[str]:
    """Ảnh nhỏ đầu hàng bảng (data.rows[k].img, đường dẫn trong dự án), "" cho hàng không ảnh; [] nếu không hàng nào có."""
    if s.get("type") != "table":
        return []
    rows = ((s.get("data") or {}).get("rows") or [])[:6]
    out = [str(r.get("img") or "").strip() if isinstance(r, dict) else "" for r in rows]
    return out if any(out) else []


def scene_assets(s: dict) -> list[tuple[str, str]]:
    """[(loại, đường dẫn trong dự án)] tệp dữ liệu cảnh cần khi dựng: clip, ảnh nền map/geo, ảnh nền chương, ảnh đầu hàng
    bảng. MỘT nguồn cho long_video.cloud_inputs và danh sách sparse-checkout của cloud_render_long.yml."""
    out: list[tuple[str, str]] = []
    if s.get("type") == "clip" and not s.get("missing") and str(s.get("source_clip") or "").strip():
        out.append(("clip", str(s["source_clip"]).strip()))
    bg = str((s.get("data") or {}).get("bg") or "").strip() if s.get("type") in ("map", "geo") else ""
    if bg:
        out.append(("ảnh nền", bg))
    if nen_path(s):
        out.append(("ảnh nền chương", nen_path(s)))
    out += [(f"ảnh hàng {k}", p) for k, p in enumerate(row_imgs(s), 1) if p]
    return out


def _uri(p: str) -> str:
    f = _root() / p if p else None
    return f.resolve().as_uri() if f is not None and f.is_file() else ""


def overlay_fields(s: dict) -> dict:
    """Trường cảnh gửi lớp chữ liên quan ảnh: nền map/geo, cờ + ghi nguồn ảnh nền chương, ảnh đầu hàng bảng (file://).
    Dùng chung cho render_segment và cổng L13 (long_video.layout_check) → L13 đo đúng bố cục sẽ dựng."""
    return {"bg_uri": map_bg_uri(s), "nen": bool(nen_path(s)),
            "nen_credit": str(s.get("nen_credit") or "") if nen_path(s) else "",
            "row_imgs": [_uri(p) for p in row_imgs(s)]}


def nen_still(img: Path, work: Path) -> Path:
    """Ảnh nền chương làm sẵn MỘT lần (Pillow): phủ kín khung phóng NEN_ZOOM, mờ, nhạt màu và tối hẳn ở đây (không ở lớp
    chữ) → 0,2 s lớp đồ họa mờ dần cuối cảnh không làm nền sáng bừng. Lưu PNG trong thư mục đoạn, dùng lại giữa các cảnh."""
    import hashlib

    from PIL import Image, ImageEnhance, ImageFilter

    out = work / f"nen_{hashlib.md5(str(img).encode('utf-8')).hexdigest()[:10]}.png"
    if out.is_file():
        return out
    w, h = round(W * NEN_ZOOM / 2) * 2, round(H * NEN_ZOOM / 2) * 2
    im = Image.open(img).convert("RGB")
    k = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * k)), max(h, round(im.height * k))), Image.LANCZOS)
    im = im.crop(((im.width - w) // 2, (im.height - h) // 2, (im.width - w) // 2 + w, (im.height - h) // 2 + h))
    im = ImageEnhance.Color(im.filter(ImageFilter.GaussianBlur(7))).enhance(0.75)
    # phủ tối dọc (trên 66 % → dưới 82 %, màu nền đồ họa) như lớp chữ cũ, tính sẵn vào ảnh
    top, bot = (10, 16, 24), (6, 9, 14)
    grad = Image.new("RGB", (1, h))
    alpha = Image.new("L", (1, h))
    for y in range(h):
        f = y / max(1, h - 1)
        grad.putpixel((0, y), tuple(round(top[c] + (bot[c] - top[c]) * f) for c in range(3)))
        alpha.putpixel((0, y), round(255 * (0.66 + 0.16 * f)))
    im = Image.composite(grad.resize((w, h)), im, alpha.resize((w, h)))
    im.save(out)
    return out


def nen_vf(phase: float) -> str:
    """Cắt khung 1920x1080 trôi chậm hình sin trên ảnh nen_still. phase = giây kể từ đầu chương → các cảnh đồ họa của chương
    (kể cả qua mối nối đoạn) trôi liền mạch. Cắt trên RGB (bước 1 px) rồi mới đổi yuv420p."""
    w, h = round(W * NEN_ZOOM / 2) * 2, round(H * NEN_ZOOM / 2) * 2
    ax, ay = (w - W) / 2, (h - H) / 2
    return (f"crop={W}:{H}:x='{ax:.1f}*(1+0.9*sin(2*PI*(t+{phase:.3f})/{NEN_PERIOD[0]}))':"
            f"y='{ay:.1f}*(1+0.9*sin(2*PI*(t+{phase:.3f})/{NEN_PERIOD[1]}))',format=yuv420p")


def map_bg_uri(s: dict) -> str:
    """Ảnh nền làm mờ của sơ đồ map (data.bg, đường dẫn trong dự án) → file:// cho lớp chữ; không có thì ""."""
    bg = str((s.get("data") or {}).get("bg") or "").strip() if s.get("type") in ("map", "geo") else ""
    if not bg:
        return ""
    f = _root() / bg
    return f.resolve().as_uri() if f.is_file() else ""


def link_scenes(timeline: list[dict]) -> None:
    """Đánh dấu cont (nối với cảnh trước) / cont_next (nối với cảnh sau) cho các cảnh đồ họa kề nhau cùng nhóm."""
    for a, b in zip(timeline, timeline[1:]):
        ka = group_key(a)
        if ka is not None and ka == group_key(b):
            a["cont_next"] = True
            b["cont"] = True
            if b["type"] == "layers":
                b["prev_on"] = (a.get("data") or {}).get("on")
            if b["type"] == "table":
                b["prev_shown"] = int((a.get("data") or {}).get("upto") or len((a.get("data") or {}).get("rows") or []))
            if b["type"] == "map":
                b["prev_data"] = a.get("data") or {}
    # sơ đồ map: cả nhóm cảnh nối liền dùng chung một bố cục (mọi điểm + mũi tên của nhóm) để nhãn không nhảy chỗ
    k = 0
    while k < len(timeline):
        j = k
        while timeline[j]["type"] == "map" and timeline[j].get("cont_next") and j + 1 < len(timeline):
            j += 1
        if timeline[k]["type"] == "map" and j > k:
            pts: dict = {}
            arr: dict = {}
            for s in timeline[k:j + 1]:
                d = s.get("data") or {}
                for p in d.get("points") or []:
                    if isinstance(p, dict):
                        pts.setdefault(_map_key(p), p)
                for a in d.get("arrows") or []:
                    if isinstance(a, dict):
                        arr.setdefault((str(a.get("from")), str(a.get("to")), str(a.get("text") or "")), a)
            grp = [s.get("data") or {} for s in timeline[k:j + 1]]
            lay = {"points": list(pts.values()), "arrows": list(arr.values()),
                   "kicker": any(str(d.get("kicker") or "").strip() for d in grp),     # khung cố định cả nhóm
                   "col": any(d.get("points") or d.get("side") for d in grp)}
            for s in timeline[k:j + 1]:
                s["map_layout"] = lay
        k = j + 1


LINK_KEYS = ("cont", "cont_next", "prev_on", "prev_shown", "prev_data", "map_layout")


def full_links(scenes: list[dict]) -> dict[int, dict]:
    """link_scenes trên CẢ bài → {idx: cờ nối} (cont / prev_shown … như overlay nhận)."""
    full = [{"idx": s["idx"], "type": s["type"], "data": s.get("data") or {}} for s in scenes]
    link_scenes(full)
    return {x["idx"]: x for x in full}


def link_segment(timeline: list[dict], scenes: list[dict]) -> None:
    """link_scenes trên CẢ bài rồi chép cờ nối về các cảnh của đoạn: hai cảnh cùng nhóm nằm hai bên ranh đoạn vẫn nối liền,
    bố cục nhóm map tính trên cả nhóm. (QA 24/12: bảng long_a02 120,32 s / 177,47 s, long_b02 110,88 s / 285,28 s mờ đi ở
    cuối đoạn rồi hiện lại từng hàng từ trống ở đoạn sau — link_scenes cũ chỉ thấy cảnh trong đoạn.)"""
    by = full_links(scenes)
    for t in timeline:
        f = by[t["idx"]]
        for k in LINK_KEYS:
            t.pop(k, None)
            if k in f:
                t[k] = f[k]


# ---------------------------------------------------------------- dựng 1 đoạn
# Thẻ màu ra luôn là SDR BT.709: vài clip DVIDS 8-bit gắn thẻ HLG/BT.2020 (w30d1_01, dv3_06, w26b_07, w26c_05) — để
# nguyên thì thẻ lan sang cả bài (ghép -c copy lấy thẻ đoạn đầu) và YouTube coi cả video là HDR (soi D1 nháp 23/12).
SDR_PARAMS = "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
SDR_TAGS = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]

# Phóng/canh từng cảnh quay (Quản lý 23/12, D1 c1.1: drone quá nhỏ → phóng 1,4 canh theo drone). Trong wave:
#   "zoom": 1.0–1.5 (mặc định 1.0), "anchor": [x, y] = vị trí chủ thể trong khung gốc, 0–1 (0,0 = góc trên trái;
#   mặc định giữa khung). Khung cắt 1920x1080 đặt giữa anchor, chạm mép thì dừng ở mép. Giữ nét: phóng > 1 chỉ với
#   clip ≥ 1920x1080; phóng > 1,5 thì chặn. Cảnh không đặt zoom/anchor dựng y hệt trước (cùng bộ lọc).
ZOOM_MAX = 1.5
ZOOM_MIN_W, ZOOM_MIN_H = 1920, 1080


def framing(s: dict) -> tuple[float, tuple[float, float] | None]:
    """(zoom, anchor) của cảnh; sai → ValueError (nội dung lỗi không kèm số cảnh)."""
    z = s.get("zoom")
    try:
        zoom = 1.0 if z in (None, "") else float(z)
    except (TypeError, ValueError):
        raise ValueError(f"zoom {z!r} không phải số") from None
    if not (1.0 <= zoom <= ZOOM_MAX):
        raise ValueError(f"zoom {zoom:g} ngoài 1,0–{ZOOM_MAX:g} (phóng quá {ZOOM_MAX:g} vỡ nét — chặn)")
    a = s.get("anchor")
    if a is None:
        return zoom, None
    try:
        ax, ay = (float(v) for v in a)
    except (TypeError, ValueError):
        raise ValueError(f"anchor {a!r} phải là [x, y] với x, y trong 0–1") from None
    if not (0.0 <= ax <= 1.0 and 0.0 <= ay <= 1.0):
        raise ValueError(f"anchor {a!r} phải là [x, y] với x, y trong 0–1")
    return zoom, (ax, ay)


def clip_vf(zoom: float = 1.0, anchor: tuple[float, float] | None = None) -> str:
    """Bộ lọc khung cho cảnh quay. Mặc định (1.0, không anchor): đúng chuỗi lọc trước 23/12."""
    if zoom == 1.0 and anchor is None:
        head = ("scale=1958:1102:force_original_aspect_ratio=increase:flags=lanczos,"
                "crop=1920:1080:x='(iw-1920)/2+14*sin(2*PI*t/5.3)':y='(ih-1080)/2+8*cos(2*PI*t/6.1)',")
    else:
        sw, sh = 2 * round(1958 * zoom / 2), 2 * round(1102 * zoom / 2)
        ax, ay = anchor or (0.5, 0.5)
        head = (f"scale={sw}:{sh}:force_original_aspect_ratio=increase:flags=lanczos,"
                f"crop=1920:1080:x='clip({ax:.4f}*iw-960+14*sin(2*PI*t/5.3),0,iw-1920)'"
                f":y='clip({ay:.4f}*ih-540+8*cos(2*PI*t/6.1),0,ih-1080)',")
    return head + f"eq=contrast=1.05:saturation=1.08,setsar=1,fps=30,format=yuv420p,{SDR_PARAMS}"


def _probe_wh(p: Path) -> tuple[int, int]:
    r = subprocess.run([_ffmpeg(), "-hide_banner", "-i", str(p)], capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    m = re.search(r"Video:.*?\b(\d{3,5})x(\d{3,5})\b", r.stderr)
    return (int(m[1]), int(m[2])) if m else (0, 0)


def _scene_base(s: dict, dur: float, out: Path, threads: int, phase: float = 0.0) -> Path:
    ff = _ffmpeg()
    common = ["-t", f"{dur:.3f}", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-r", str(FPS),
              "-pix_fmt", "yuv420p", *SDR_TAGS, "-threads", str(threads), str(out)]
    if s["type"] == "clip" and not s.get("missing"):
        clip = _root() / s["source_clip"]
        if not clip.exists():
            raise FileNotFoundError(f"cảnh {s['idx']}: thiếu clip {s['source_clip']}")
        off = float(s.get("clip_offset") or 0.0)
        try:
            zoom, anchor = framing(s)
        except ValueError as e:
            raise ValueError(f"cảnh {s['idx']}: {e}") from None
        if zoom > 1.0:
            w0, h0 = _probe_wh(clip)
            if w0 < ZOOM_MIN_W or h0 < ZOOM_MIN_H:
                raise ValueError(f"cảnh {s['idx']}: phóng {zoom:g} cần clip ≥ {ZOOM_MIN_W}x{ZOOM_MIN_H}, "
                                 f"{clip.name} là {w0}x{h0} (vỡ nét) — bỏ zoom hoặc đổi clip")
        vf = clip_vf(zoom, anchor)
        _run([ff, "-y", "-threads", str(threads), "-stream_loop", "-1", "-ss", f"{off:.2f}", "-i", str(clip),
              "-vf", vf] + common, f"cảnh {s['idx']} clip")
    elif nen_path(s):   # đồ họa có ảnh nền chương: ảnh mờ + tối trôi chậm ở nền, lớp chữ phủ tối trong
        img = _root() / nen_path(s)
        if not img.is_file():
            raise FileNotFoundError(f"cảnh {s['idx']}: thiếu ảnh nền chương {nen_path(s)}")
        _run([ff, "-y", "-threads", str(threads), "-loop", "1", "-framerate", str(FPS),
              "-i", str(nen_still(img, out.parent)), "-vf", nen_vf(phase)] + common, f"cảnh {s['idx']} nền ảnh chương")
    else:   # đồ họa toàn màn hình: lớp chữ phủ kín, nền chỉ để giữ nhịp khung
        _run([ff, "-y", "-threads", str(threads), "-f", "lavfi", "-i", f"color=c=0x0b1118:s={W}x{H}:r={FPS}"] + common,
             f"cảnh {s['idx']} nền")
    return out


def _scene_audio(s: dict, dur: float, tts: dict | None, sfx: dict, out: Path, threads: int) -> Path:
    ff = _ffmpeg()
    fmt = ["-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", "-t", f"{dur:.3f}", str(out)]
    if tts:
        _run([ff, "-y", "-threads", str(threads), "-i", tts["audio"], "-af",
              f"aresample=48000,adelay={int(LEAD * 1000)}:all=1,apad"] + fmt, f"cảnh {s['idx']} lời")
    elif s["type"] == "chapter" and sfx.get("whoosh"):
        _run([ff, "-y", "-threads", str(threads), "-i", str(sfx["whoosh"]), "-af", "aresample=48000,volume=0.55,apad"]
             + fmt, f"cảnh {s['idx']} whoosh")
    else:
        _run([ff, "-y", "-threads", str(threads), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"] + fmt,
             f"cảnh {s['idx']} lặng")
    return out


def _concat(parts: list[Path], out: Path, work: Path, extra: list[str]) -> Path:
    lst = work / (out.stem + "_list.txt")
    lst.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in parts), encoding="utf-8")
    _run([_ffmpeg(), "-y", "-f", "concat", "-safe", "0", "-i", str(lst)] + extra + [str(out)], f"ghép {out.name}")
    return out


def _disclaimer(job: dict) -> dict | None:
    try:
        from app.renderer_v9 import disclaimer_cfg
    except Exception:
        return None
    cfg = disclaimer_cfg(job)
    return {"text": cfg["text"], "until": max(5.0, float(cfg["duration"]))} if cfg else None


def _video_frames(p: Path) -> int:
    """Số khung hình trong tệp (đọc gói, không giải mã)."""
    r = subprocess.run([_ffmpeg(), "-v", "error", "-i", str(p), "-map", "0:v:0", "-c", "copy", "-f", "framemd5", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return sum(1 for ln in r.stdout.splitlines() if ln and not ln.startswith("#"))


def _grabber(page):
    """Hàm chụp lớp chữ (PNG nền trong suốt). Ưu tiên CDP captureScreenshot optimizeForSpeed (nén PNG nhanh hơn nhiều);
    Chromium cũ không hỗ trợ thì dùng page.screenshot."""
    import base64

    try:
        cdp = page.context.new_cdp_session(page)
        cdp.send("Emulation.setDefaultBackgroundColorOverride", {"color": {"r": 0, "g": 0, "b": 0, "a": 0}})
        args = {"format": "png", "optimizeForSpeed": True, "captureBeyondViewport": False}
        base64.b64decode(cdp.send("Page.captureScreenshot", args)["data"])
        return lambda: base64.b64decode(cdp.send("Page.captureScreenshot", args)["data"])
    except Exception:
        return lambda: page.screenshot(type="png", omit_background=True)


def render_segment(job: dict, seg_no: int, out_dir: Path, *, threads: int = 2, overlay_fps: int | None = None,
                   sample: bool = False) -> dict:
    """Dựng đoạn seg_no thành <out_dir>/<id>_seg<NN>.mp4 (hình + lời + phụ đề) và <id>_seg<NN>.json (mốc cảnh)."""
    from playwright.sync_api import sync_playwright

    from app.audio import ensure_default_audio_assets
    from app.motion_renderer import _find_browser_exe

    vid = job["id"]
    scenes = flatten(job)
    segs = plan_segments(scenes, float(job.get("segment_sec") or DEFAULT_SEGMENT_SEC))
    if not 0 <= seg_no < len(segs):
        raise ValueError(f"đoạn {seg_no} không có (job có {len(segs)} đoạn)")
    out_dir = Path(out_dir)
    work = out_dir / f"_work_{vid}" / f"seg{seg_no:02d}"
    work.mkdir(parents=True, exist_ok=True)
    cache = out_dir / f"_work_{vid}" / "tts"
    voice = job.get("voice") or ""
    rate = job.get("rate") or DEFAULT_RATE
    import os

    seed = tts_seed_dir(vid)
    seed = seed if seed.is_dir() else None
    seed_only = str(job.get("language") or "") in TTS_SEED_ONLY_LANGS and os.environ.get("GITHUB_ACTIONS") == "true"
    ofps = int(overlay_fps or job.get("overlay_fps") or FPS)
    sfx = ensure_default_audio_assets()

    timeline: list[dict] = []
    bases: list[Path] = []
    auds: list[Path] = []
    t = 0.0
    draft = bool(job.get("draft"))
    # pha trôi ảnh nền chương = giây kể từ đầu chương; chương bắt đầu ở đoạn trước → cộng thời gian đã trôi (giọng có sẵn)
    chap_t0: dict[int, float] = {}
    if any(nen_path(scenes[i]) for i in segs[seg_no]):
        chap_t0[scenes[segs[seg_no][0]]["chapter_no"]] = -chapter_elapsed(scenes, segs[seg_no][0], voice, rate, cache, seed)
    links = full_links(scenes)                       # cờ nối cả bài: hàng bảng mang sang từ cảnh trước (reveal_times)
    for idx in segs[seg_no]:
        s = scenes[idx]
        chap_t0.setdefault(s["chapter_no"], t)
        if s["type"] == "clip" and not str(s.get("source_clip") or "").strip():
            if not draft:
                raise ValueError(f"cảnh {idx}: THIẾU clip — chỉ dựng được ở bản nháp (--draft)")
            s = {**s, "missing": True}
        tts = _tts(s["narration"], voice, rate, cache, seed, seed_only) if str(s.get("narration") or "").strip() else None
        dur = scene_dur(s, tts)
        if idx == len(scenes) - 1 and tts:          # câu cuối của bài: lặng ≥ END_TAIL trước khi hết video
            dur = max(dur, round(LEAD + float(tts["duration"]) + END_TAIL, 3))
        caps = captions(s.get("narration") or "", tts["words"] if tts else [], t + LEAD)
        timeline.append({"idx": idx, "type": s["type"], "t0": round(t, 3), "dur": round(dur, 3),
                         "chapter_no": s["chapter_no"], "chapter_title": s["chapter_title"],
                         "label": s.get("label") or "", "data": s.get("data") or {}, "caps": caps,
                         "source_clip": s.get("source_clip") or "", "clip_offset": s.get("clip_offset"),
                         "source": s.get("source") or (s.get("data") or {}).get("source") or "",
                         "reveal": reveal_times(s, tts, dur, table_pre(s, links.get(idx))), "card": caption_card(s, tts),
                         "missing": bool(s.get("missing")), "note": str(s.get("note") or "") if s.get("missing") else "",
                         **overlay_fields(s),
                         **({"zoom": s.get("zoom"), "anchor": s.get("anchor")}
                            if s["type"] == "clip" and (s.get("zoom") not in (None, "") or s.get("anchor") is not None)
                            else {})})
        bases.append(_scene_base(s, dur, work / f"base_{idx:03d}.mp4", threads, phase=t - chap_t0[s["chapter_no"]]))
        auds.append(_scene_audio(s, dur, tts, sfx, work / f"aud_{idx:03d}.wav", threads))
        t += dur
    seg_dur = t
    link_segment(timeline, scenes)
    base = _concat(bases, work / "base.mp4", work, ["-c", "copy"])
    narr = _concat(auds, work / "narr.wav", work, ["-c", "copy"])

    payload = {"accent": job.get("accent_color") or "#ffcc00", "lang": job.get("language") or "", "draft": draft,
               "sample": bool(sample or job.get("sample")),
               "chapter_count": len(job.get("chapters") or []), "scenes": timeline,
               "disclaimer": _disclaimer(job) if seg_no == 0 else None, "center": bool(job.get("can_giua"))}
    out_mp4 = out_dir / f"{vid}_seg{seg_no:02d}.mp4"
    err_log = work / "ffmpeg_overlay.log"
    n_frames = int(math.ceil(seg_dur * ofps))
    # Hình ra ĐÚNG n_out khung, chưa có tiếng; tiếng ghép ở bước sau, đệm lặng vừa khít n_out / FPS. Bản cũ dựng chung
    # hình + tiếng rồi cắt -t: trên cloud, đoạn kết bằng cảnh đồ họa mất 6–7 khung cuối → mỗi mối nối khựng ~0,2 s
    # (long_a02 24/12, QA L1 29,90 fps). tpad nhân khung nền cuối để không bao giờ hết nền trước n_out.
    n_out = max(1, int(math.ceil(seg_dur * FPS - 1e-6)))
    out_dur = n_out / FPS
    vid_mp4 = work / "hinh.mp4"
    cmd = [_ffmpeg(), "-y", "-threads", str(threads),
           "-i", str(base), "-f", "image2pipe", "-vcodec", "png", "-r", str(ofps), "-i", "-",
           "-filter_complex", f"[0:v]tpad=stop_mode=clone:stop_duration=2[b];"
                              f"[b][1:v]overlay=0:0:eof_action=repeat,fps={FPS},format=yuv420p,{SDR_PARAMS}[v]",
           "-map", "[v]", "-frames:v", str(n_out), "-an",
           "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-r", str(FPS), "-g", str(FPS * 2),
           "-profile:v", "high", "-pix_fmt", "yuv420p", *SDR_TAGS, "-threads", str(threads), str(vid_mp4)]
    with sync_playwright() as p:
        kw: dict[str, Any] = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
        exe = _find_browser_exe()
        if exe:
            kw["executable_path"] = exe
        browser = p.chromium.launch(**kw)
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        page.goto(OVERLAY_PATH.resolve().as_uri(), wait_until="load")
        page.evaluate("d => window.initLong(d)", payload)
        grab = _grabber(page)
        shots = 0
        with err_log.open("wb") as ef:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=ef)
            try:
                last_key, png = None, b""
                # gửi dư 1 giây khung cuối: ffmpeg trên cloud (bản Linux) bỏ 6–7 khung chót khi lớp chữ hết hình
                # (25/12, a02 đoạn 5: 753/760 khung dù nền còn dư); -frames:v cắt đúng n_out
                for i in range(n_frames + ofps):
                    if i < n_frames:
                        key = page.evaluate("t => window.renderAt(t)", i / ofps)
                        if key != last_key or not png:      # khung giống hệt khung trước → gửi lại ảnh cũ
                            png, last_key = grab(), key
                            shots += 1
                    try:
                        proc.stdin.write(png)
                    except OSError:      # ống đóng vì đã đủ khung (Linux: BrokenPipe, Windows: EINVAL); lỗi thật → rc bên dưới
                        break
            finally:
                try:
                    proc.stdin.close()
                except Exception:
                    pass
            rc = proc.wait()
        browser.close()
    if rc != 0:
        raise RuntimeError(f"ffmpeg lỗi (lớp chữ đoạn {seg_no}): {err_log.read_text(encoding='utf-8', errors='ignore')[-1200:]}")
    raw = _video_frames(vid_mp4)
    if raw < n_out:     # dự phòng: vẫn thiếu vài khung chót → nhân khung cuối cho đủ (thiếu > 0,5 s là lỗi thật, để kiểm dưới bắt)
        if n_out - raw > FPS // 2:
            raise RuntimeError(f"đoạn {seg_no}: hình có {raw} khung, cần {n_out} — thiếu quá 0,5 s")
        print(f"đoạn {seg_no}: bù {n_out - raw} khung chót ({raw} → {n_out})", flush=True)
        bu = work / "hinh_bu.mp4"
        _run([_ffmpeg(), "-y", "-threads", str(threads), "-i", str(vid_mp4),
              "-vf", f"tpad=stop_mode=clone:stop_duration=2,{SDR_PARAMS}", "-frames:v", str(n_out), "-an",
              "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-r", str(FPS), "-g", str(FPS * 2),
              "-profile:v", "high", "-pix_fmt", "yuv420p", *SDR_TAGS, str(bu)], f"bù khung chót đoạn {seg_no}")
        vid_mp4 = bu
    _run([_ffmpeg(), "-y", "-threads", str(threads), "-i", str(vid_mp4), "-i", str(narr), "-map", "0:v", "-map", "1:a",
          "-c:v", "copy", "-af", f"apad=whole_dur={out_dur:.6f},atrim=end={out_dur:.6f}",
          "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(out_mp4)],
         f"ghép tiếng đoạn {seg_no}")
    got = _video_frames(out_mp4)
    if got != n_out:
        raise RuntimeError(f"đoạn {seg_no}: hình có {got} khung, cần {n_out} ({seg_dur:.3f} s × {FPS}) — mối nối sẽ khựng")
    # duration = độ dài thật của tệp đoạn (hình = tiếng = n_out khung): ghép, mốc chương, tổng -t đều cộng theo số này
    meta = {"id": vid, "engine": ENGINE, "segment": seg_no, "segments": len(segs), "duration": round(out_dur, 3),
            "scenes_dur": round(seg_dur, 3), "video_frames": got,
            "overlay_frames": n_frames, "overlay_shots": shots, "disclaimer": bool(payload.get("disclaimer")),
            "overlay_md5": hashlib.md5(OVERLAY_PATH.read_bytes()).hexdigest(),     # cổng L13: khuôn dùng lúc dựng
            "path": str(out_mp4), "scenes": [{k: v for k, v in x.items() if k not in ("caps", "data")} for x in timeline]}
    (out_dir / f"{vid}_seg{seg_no:02d}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    if not job.get("keep_work"):       # ổ E sát ngưỡng: bỏ tệp tạm của đoạn (giữ bộ đệm giọng đọc ở _work_<id>/tts)
        for f in list(work.glob("*")):
            if f.is_file():
                f.unlink()
        try:
            work.rmdir()
        except OSError:
            pass
    return meta


# ---------------------------------------------------------------- ghép + nhạc nền + mốc chương
def _ts(sec: float) -> str:
    sec = int(round(sec))
    h, m, s = sec // 3600, (sec % 3600) // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def chapters_text(metas: list[dict]) -> str:
    """Mốc chương cho mô tả YouTube: mốc đầu 0:00, mỗi chương 1 dòng "m:ss Tên chương"."""
    starts: dict[int, tuple[float, str]] = {}
    off = 0.0
    for m in sorted(metas, key=lambda x: x["segment"]):
        for s in m["scenes"]:
            starts.setdefault(s["chapter_no"], (off + s["t0"], s["chapter_title"]))
        off += m["duration"]
    lines = []
    for k, (no, (t0, title)) in enumerate(sorted(starts.items())):
        lines.append(f"{_ts(0 if k == 0 else t0)} {title}")
    return "\n".join(lines)


def assemble(job: dict, out_dir: Path, *, threads: int = 2) -> dict:
    """Ghép mọi đoạn đã dựng (-c copy hình), phủ nhạc nền liền mạch có hạ nhạc khi có lời, ghi mốc chương."""
    from app.audio import BGM_DIR

    vid = job["id"]
    out_dir = Path(out_dir)
    n = len(plan_segments(flatten(job), float(job.get("segment_sec") or DEFAULT_SEGMENT_SEC)))
    metas = []
    for k in range(n):
        mp = out_dir / f"{vid}_seg{k:02d}.json"
        if not mp.exists():
            raise FileNotFoundError(f"chưa dựng đoạn {k}: {mp.name}")
        m = json.loads(mp.read_text(encoding="utf-8"))
        seg = Path(m["path"])
        if not seg.is_file():           # đoạn dựng ở máy khác (GitHub, ma trận theo đoạn) rồi gom về đây: tìm theo tên tệp
            alt = out_dir / re.split(r"[\\/]", str(m["path"]))[-1]
            if not alt.is_file():
                raise FileNotFoundError(f"thiếu tệp đoạn {k}: {m['path']} (cũng không có {alt})")
            m["path"] = str(alt)
        metas.append(m)
    total = sum(m["duration"] for m in metas)
    work = out_dir / f"_work_{vid}"
    work.mkdir(parents=True, exist_ok=True)
    lst = work / "segments.txt"
    lst.write_text("".join(f"file '{Path(m['path']).resolve().as_posix()}'\n" for m in metas), encoding="utf-8")
    bgm = Path(job.get("bgm") or (BGM_DIR / DEFAULT_BGM))
    if not bgm.is_absolute():
        bgm = _root() / bgm
    vol = float(job.get("bgm_volume") or DEFAULT_BGM_VOLUME)
    final = out_dir / f"{vid}.mp4"
    fade = max(0.0, total - 2.0)
    _run([_ffmpeg(), "-y", "-threads", str(threads), "-f", "concat", "-safe", "0", "-i", str(lst),
          "-stream_loop", "-1", "-i", str(bgm),
          "-filter_complex",
          f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol:.3f},afade=t=in:d=1.2,"
          f"afade=t=out:st={fade:.2f}:d=2[bg];[0:a]asplit=2[vox][key];"
          "[bg][key]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=450[duck];"
          "[vox][duck]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000[a]",
          "-map", "0:v", "-map", "[a]", "-t", f"{total:.3f}", "-c:v", "copy",
          "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(final)], "ghép video")
    chap = chapters_text(metas)
    info = {"id": vid, "engine": ENGINE, "path": str(final), "duration": round(total, 3), "segments": n,
            "chapters": chap}
    (out_dir / f"{vid}_chapters.txt").write_text(chap + "\n", encoding="utf-8")
    (out_dir / f"{vid}_render.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    return info


# ---------------------------------------------------------------- CLI
def _main(argv: list[str]) -> int:
    import argparse

    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="python -m app.renderer_long")
    ap.add_argument("job")
    ap.add_argument("--out", default="output/long")
    ap.add_argument("--segment", type=int, action="append")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--assemble", action="store_true")
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--overlay-fps", type=int)
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args(argv)
    job = json.loads(Path(a.job).read_text(encoding="utf-8"))
    scenes = flatten(job)
    segs = plan_segments(scenes, float(job.get("segment_sec") or DEFAULT_SEGMENT_SEC))
    if a.plan or not (a.segment or a.all or a.assemble):
        est = sum(estimate_dur(s) for s in scenes)
        print(f"{job['id']}: {len(job.get('chapters') or [])} chương, {len(scenes)} cảnh, ~{est:.0f}s ước lượng, "
              f"{len(segs)} đoạn")
        for k, sg in enumerate(segs):
            print(f"  đoạn {k}: cảnh {sg[0]}–{sg[-1]} (~{sum(estimate_dur(scenes[i]) for i in sg):.0f}s)")
        return 0
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    todo = list(range(len(segs))) if a.all else (a.segment or [])
    for k in todo:
        m = render_segment(job, k, out, threads=a.threads, overlay_fps=a.overlay_fps, sample=a.sample)
        print(f"đoạn {k}: {m['duration']:.1f}s, {m.get('video_frames')} khung → {m['path']}")
    if a.all or a.assemble:
        info = assemble(job, out, threads=a.threads)
        print(f"video: {info['duration']:.1f}s → {info['path']}\nmốc chương:\n{info['chapters']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))

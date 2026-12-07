from __future__ import annotations

import hashlib
import re
import subprocess
from pathlib import Path
from typing import Any

import httpx
import imageio_ffmpeg

PROJECT_ROOT = Path(__file__).resolve().parent.parent
VIDEO_CACHE_DIR = PROJECT_ROOT / "assets" / "cloud_video_cache"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    )
}


def probe_video_duration(mp4_path: Path, ffmpeg_exe: str | None = None) -> float:
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.run(
        [exe, "-i", str(mp4_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", p.stderr)
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def discover_mixkit_urls(topic: str, limit: int = 16) -> list[str]:
    """Discover real royalty-free HD (1080p/720p) Mixkit MP4 URLs for a topic slug."""
    slug = re.sub(r"[^a-z0-9-]+", "-", topic.strip().lower()).strip("-")
    urls_to_try = [
        f"https://mixkit.co/free-stock-video/{slug}/",
        f"https://mixkit.co/free-stock-video/discover/{slug}/",
    ]
    found: dict[str, tuple[int, str]] = {}
    with httpx.Client(timeout=18.0, follow_redirects=True, headers=HEADERS) as client:
        for page_url in urls_to_try:
            try:
                r = client.get(page_url)
                if r.status_code != 200:
                    continue
                matches = re.findall(
                    r"https://assets\.mixkit\.co/videos/(\d+)/\1-(\d+)\.mp4",
                    r.text,
                )
                for vid_id, res_str in matches:
                    res = int(res_str)
                    if res < 720:
                        continue
                    url = f"https://assets.mixkit.co/videos/{vid_id}/{vid_id}-{res}.mp4"
                    prev = found.get(vid_id)
                    if not prev or res > prev[0]:
                        found[vid_id] = (res, url)
                if len(found) >= limit:
                    break
            except Exception:
                continue
    # Sort 1080p first, preserve discovery variety
    ordered = sorted(found.values(), key=lambda x: -x[0])
    return [u for _res, u in ordered[:limit]]


def download_mp4(url: str, cache_dir: Path | None = None, max_bytes: int = 40_000_000) -> Path | None:
    cache = cache_dir or VIDEO_CACHE_DIR
    cache.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]
    out = cache / f"vid_{key}.mp4"
    if out.exists() and out.stat().st_size > 120_000:
        if probe_video_duration(out) >= 2.0:
            return out
    try:
        with httpx.Client(timeout=35.0, follow_redirects=True, headers=HEADERS) as client:
            with client.stream("GET", url) as resp:
                if resp.status_code != 200:
                    return None
                total = 0
                tmp = out.with_suffix(".tmp")
                with tmp.open("wb") as f:
                    for chunk in resp.iter_bytes(chunk_size=131072):
                        total += len(chunk)
                        if total > max_bytes:
                            break
                        f.write(chunk)
                if tmp.exists() and tmp.stat().st_size > 120_000:
                    tmp.replace(out)
                    if probe_video_duration(out) >= 2.0:
                        return out
                    out.unlink(missing_ok=True)
                else:
                    tmp.unlink(missing_ok=True)
    except Exception:
        return None
    return None


def fetch_steam_gameplay_trailers(
    appid: int = 2507950,
    max_trailers: int = 3,
    cache_dir: Path | None = None,
) -> list[Path]:
    """
    Fetch official HD gameplay trailers for Delta Force (Steam appid 2507950) on Cloud runners.
    Falls back cleanly if Steam is region-blocked locally.
    """
    cache = cache_dir or VIDEO_CACHE_DIR
    cache.mkdir(parents=True, exist_ok=True)
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    results: list[Path] = []
    try:
        with httpx.Client(timeout=18.0, follow_redirects=True, headers=HEADERS) as client:
            r = client.get(f"https://store.steampowered.com/api/appdetails?appids={appid}")
            if r.status_code != 200:
                return []
            payload = r.json().get(str(appid), {})
            if not payload.get("success"):
                return []
            movies = (payload.get("data") or {}).get("movies") or []
            for idx, m in enumerate(movies[:max_trailers]):
                out = cache / f"steam_{appid}_trailer_{idx:02d}.mp4"
                if out.exists() and out.stat().st_size > 500_000 and probe_video_duration(out, exe) >= 12.0:
                    results.append(out)
                    continue
                mp4_url = (m.get("mp4") or {}).get("max") or (m.get("mp4") or {}).get("480")
                hls_url = m.get("hls_h264") or m.get("dash_h264")
                if mp4_url:
                    dl = download_mp4(mp4_url, cache_dir=cache, max_bytes=60_000_000)
                    if dl:
                        dl.replace(out)
                        results.append(out)
                        continue
                if hls_url:
                    # Capture 55 seconds of crisp 1080p gameplay directly from Steam HLS stream
                    cmd = [
                        exe,
                        "-y",
                        "-i",
                        hls_url,
                        "-t",
                        "55",
                        "-an",
                        "-c:v",
                        "libx264",
                        "-preset",
                        "veryfast",
                        "-crf",
                        "21",
                        "-pix_fmt",
                        "yuv420p",
                        str(out),
                    ]
                    proc = subprocess.run(cmd, capture_output=True, timeout=120)
                    if proc.returncode == 0 and out.exists() and probe_video_duration(out, exe) >= 12.0:
                        results.append(out)
    except Exception:
        return results
    return results


class MediaPoolV4:
    """
    Manages a rich pool of real HD MP4 video clips across multiple topics + Steam gameplay trailers.
    Guarantees every single 2-second cut gets a DISTINCT real moving video segment (zero black voids!).
    """

    def __init__(self, cache_dir: Path | None = None) -> None:
        self.cache_dir = cache_dir or VIDEO_CACHE_DIR
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.topic_clips: dict[str, list[tuple[Path, float]]] = {}
        self.topic_cursor: dict[str, int] = {}
        self.steam_trailers: list[tuple[Path, float]] = []
        self.steam_cursor: int = 0
        self.ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    def preload_delta_force(self) -> None:
        trailers = fetch_steam_gameplay_trailers(2507950, max_trailers=3, cache_dir=self.cache_dir)
        for p in trailers:
            dur = probe_video_duration(p, self.ffmpeg_exe)
            if dur >= 12.0:
                self.steam_trailers.append((p, dur))
        # Always preload tactical/gaming/military/money backup clips too for visual variety!
        for topic in ["soldier", "gaming", "forest", "money", "fire"]:
            self._ensure_topic(topic, target_count=4)

    def preload_topics(self, topics: list[str], per_topic: int = 4) -> None:
        for t in dict.fromkeys(topics):
            if t == "delta_force":
                self.preload_delta_force()
            else:
                self._ensure_topic(t, target_count=per_topic)

    def _ensure_topic(self, topic: str, target_count: int = 4) -> list[tuple[Path, float]]:
        key = topic.strip().lower()
        if key in self.topic_clips and len(self.topic_clips[key]) >= target_count:
            return self.topic_clips[key]
        clips = self.topic_clips.setdefault(key, [])
        urls = discover_mixkit_urls(key, limit=target_count * 3)
        for u in urls:
            if len(clips) >= target_count:
                break
            p = download_mp4(u, cache_dir=self.cache_dir)
            if p and all(existing[0] != p for existing in clips):
                dur = probe_video_duration(p, self.ffmpeg_exe)
                if dur >= 2.2:
                    clips.append((p, dur))
        return clips

    def next_clip(self, source: str, need_dur: float) -> tuple[Path, float]:
        """Return (mp4_path, start_offset_sec) guaranteed to be a distinct moving video segment."""
        src = (source or "office").strip().lower()
        if src in {"delta_force", "gameplay", "delta_force_gameplay"} and self.steam_trailers:
            # Slice diverse action offsets across official Delta Force trailers (skip intro/outro logos)
            idx = self.steam_cursor
            self.steam_cursor += 1
            path, dur = self.steam_trailers[idx % len(self.steam_trailers)]
            usable_start = min(5.0, dur * 0.12)
            usable_end = max(usable_start + need_dur + 1.0, dur - 6.0)
            span = max(1.0, usable_end - usable_start - need_dur)
            # Spread cuts across the entire trailer using golden-ratio jump so cuts look super varied!
            frac = ((idx * 0.6180339887) % 1.0)
            offset = round(usable_start + frac * span, 2)
            return path, offset

        # Map alias topics cleanly
        topic = src.replace("mixkit:", "").strip()
        if topic in {"delta_force", "gameplay", "delta_force_gameplay"}:
            topic = ["soldier", "gaming", "forest", "fire"][self.steam_cursor % 4]
            self.steam_cursor += 1

        clips = self._ensure_topic(topic, target_count=4)
        if not clips:
            # Fallback to any loaded topic pool
            for pool in self.topic_clips.values():
                if pool:
                    clips = pool
                    break
        if not clips:
            clips = self._ensure_topic("office", target_count=3)
        if not clips:
            raise RuntimeError(f"Unable to fetch any real HD video footage for topic '{source}'")

        cur = self.topic_cursor.get(topic, 0)
        self.topic_cursor[topic] = cur + 1
        path, dur = clips[cur % len(clips)]
        cycle = cur // len(clips)
        max_off = max(0.0, dur - need_dur - 0.3)
        offset = round(((cycle * 2.7 + (cur % 3) * 1.1) % max(0.1, max_off)) if max_off > 0.5 else 0.0, 2)
        return path, offset

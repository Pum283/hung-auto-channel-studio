from __future__ import annotations

import hashlib
from pathlib import Path

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = PROJECT_ROOT / "assets" / "cloud_media"


def fetch_wikimedia_image(query: str, dest_dir: Path | None = None) -> Path | None:
    """
    Fetch a real high-resolution Public Domain / CC photograph from Wikimedia Commons API.
    Runs cleanly on Cloud runners (GitHub Actions / Google Colab) with zero API keys.
    """
    if not query or not query.strip():
        return None
    cache = dest_dir or CACHE_DIR
    cache.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(query.strip().lower().encode("utf-8")).hexdigest()[:12]
    for ext in (".jpg", ".png", ".jpeg"):
        existing = cache / f"wm_{key}{ext}"
        if existing.exists() and existing.stat().st_size > 15_000:
            return existing

    headers = {
        "User-Agent": "HungAutoChannelStudio/3.0 (https://github.com/Pum283; educational media pipeline)"
    }
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrnamespace": "6",  # File: namespace
        "gsrsearch": f"{query} filetype:bitmap",
        "gsrlimit": "8",
        "prop": "imageinfo",
        "iiprop": "url|size|mime",
        "iiurlwidth": "1400",
    }

    try:
        with httpx.Client(timeout=20.0, follow_redirects=True, headers=headers) as client:
            r = client.get("https://commons.wikimedia.org/w/api.php", params=params)
            if r.status_code != 200:
                return None
            pages = (r.json().get("query") or {}).get("pages") or {}
            candidates = []
            for p in pages.values():
                infos = p.get("imageinfo") or []
                if not infos:
                    continue
                ii = infos[0]
                mime = (ii.get("mime") or "").lower()
                if mime not in {"image/jpeg", "image/png"}:
                    continue
                w = int(ii.get("width") or 0)
                h = int(ii.get("height") or 0)
                if w < 600 or h < 400:
                    continue
                thumb_url = ii.get("thumburl") or ii.get("url")
                if thumb_url:
                    candidates.append((w * h, thumb_url, ".png" if mime == "image/png" else ".jpg"))

            candidates.sort(key=lambda x: x[0], reverse=True)
            for _area, url, ext in candidates[:3]:
                img_res = client.get(url)
                if img_res.status_code == 200 and len(img_res.content) > 15_000:
                    out_path = cache / f"wm_{key}{ext}"
                    out_path.write_bytes(img_res.content)
                    return out_path
    except Exception:
        return None
    return None

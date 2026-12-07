from __future__ import annotations

from typing import Any

from app.db import add_analytics_snapshot, list_analytics, list_videos, log_activity
from app.publisher import YOUTUBE_SCOPES, YOUTUBE_TOKEN_FILE


def sync_youtube_stats() -> dict[str, Any]:
    """Pull latest view/like/comment statistics for all uploaded YouTube videos via YouTube Data API v3."""
    if not YOUTUBE_TOKEN_FILE.exists():
        return {
            "ok": False,
            "needs_setup": True,
            "message": "Chưa kết nối YouTube API để kéo số liệu tự động. Bạn vẫn có thể nhập/theo dõi chỉ số thủ công hoặc kết nối YouTube OAuth.",
        }

    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials.from_authorized_user_file(str(YOUTUBE_TOKEN_FILE), YOUTUBE_SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        YOUTUBE_TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")

    youtube = build("youtube", "v3", credentials=creds)
    uploaded = [v for v in list_videos() if (v.get("youtube_video_id") or "").strip()]
    if not uploaded:
        return {"ok": True, "synced": 0, "message": "Chưa có video nào được đăng lên YouTube để kéo thống kê."}

    yt_ids = [v["youtube_video_id"] for v in uploaded]
    id_map = {v["youtube_video_id"]: v for v in uploaded}
    res = youtube.videos().list(part="statistics", id=",".join(yt_ids[:50])).execute()

    synced = 0
    for item in res.get("items", []):
        yt_id = item["id"]
        stats = item.get("statistics", {})
        rec = id_map.get(yt_id)
        if not rec:
            continue
        add_analytics_snapshot(
            {
                "platform": "youtube",
                "video_id": rec["id"],
                "channel_id": rec.get("channel_id", ""),
                "views": int(stats.get("viewCount", 0)),
                "likes": int(stats.get("likeCount", 0)),
                "comments": int(stats.get("commentCount", 0)),
                "notes": f"Auto-sync YouTube ({yt_id})",
            }
        )
        synced += 1

    log_activity(None, "analytics_sync_youtube", f"Synced {synced} YouTube videos")
    return {"ok": True, "synced": synced, "message": f"Đã đồng bộ số liệu cho {synced} video YouTube."}


def get_performance_summary() -> dict[str, Any]:
    snaps = list_analytics(200)
    total_views = sum(s["views"] for s in snaps)
    total_likes = sum(s["likes"] for s in snaps)
    total_comments = sum(s["comments"] for s in snaps)
    total_subs = sum(s["subs_gained"] for s in snaps)
    retentions = [s["retention_pct"] for s in snaps if s["retention_pct"] > 0]
    avg_retention = round(sum(retentions) / len(retentions), 1) if retentions else 0.0
    return {
        "snapshots_count": len(snaps),
        "total_views": total_views,
        "total_likes": total_likes,
        "total_comments": total_comments,
        "total_subs_gained": total_subs,
        "avg_retention_pct": avg_retention,
        "recent": snaps[:30],
    }

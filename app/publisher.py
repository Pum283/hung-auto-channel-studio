from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import httpx

from app.db import PROJECT_ROOT, get_video, log_activity, update_video_fields

CREDENTIALS_DIR = PROJECT_ROOT / "credentials"
EXPORTS_DIR = PROJECT_ROOT / "exports" / "approved"

YOUTUBE_CLIENT_SECRET = CREDENTIALS_DIR / "youtube_client_secret.json"
YOUTUBE_TOKEN_FILE = CREDENTIALS_DIR / "youtube_token.json"
YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]

TIKTOK_CONFIG_FILE = CREDENTIALS_DIR / "tiktok_config.json"


def _youtube_token_path(channel_id: str | None = None) -> Path:
    if channel_id:
        p = CREDENTIALS_DIR / f"yt_{channel_id}_token.json"
        if p.exists():
            return p
    return YOUTUBE_TOKEN_FILE


def get_credentials_status() -> dict[str, Any]:
    channel_tokens = sorted(p.stem.replace("yt_", "").replace("_token", "") for p in CREDENTIALS_DIR.glob("yt_*_token.json"))
    return {
        "youtube": {
            "client_secret_present": YOUTUBE_CLIENT_SECRET.exists(),
            "token_present": YOUTUBE_TOKEN_FILE.exists() or len(channel_tokens) > 0,
            "connected_channels": channel_tokens,
            "ready": YOUTUBE_CLIENT_SECRET.exists() and (YOUTUBE_TOKEN_FILE.exists() or len(channel_tokens) > 0),
            "client_secret_path": str(YOUTUBE_CLIENT_SECRET),
        },
        "tiktok": {
            "config_present": TIKTOK_CONFIG_FILE.exists(),
            "ready": _load_tiktok_token() is not None,
            "config_path": str(TIKTOK_CONFIG_FILE),
        },
    }


def _load_tiktok_token() -> str | None:
    if not TIKTOK_CONFIG_FILE.exists():
        return None
    try:
        data = json.loads(TIKTOK_CONFIG_FILE.read_text(encoding="utf-8"))
        tok = (data.get("access_token") or "").strip()
        return tok or None
    except Exception:
        return None


def export_approved_package(video_id: str) -> Path:
    """Copy approved MP4, thumbnail, and ready-to-paste captions to exports/approved/<video_id>/."""
    rec = get_video(video_id)
    if not rec:
        raise ValueError(f"Video not found: {video_id}")

    dest = EXPORTS_DIR / video_id
    dest.mkdir(parents=True, exist_ok=True)

    video_path = Path(rec["video_path"])
    if video_path.exists():
        shutil.copy2(video_path, dest / f"{video_id}.mp4")

    thumb_path = Path(rec["thumbnail_path"])
    if thumb_path.exists():
        shutil.copy2(thumb_path, dest / f"{video_id}_thumb.png")

    tags = rec.get("hashtags") or []
    tags_str = " ".join(t if t.startswith("#") else f"#{t}" for t in tags)
    yt_caption = f"{rec['title']}\n\n{rec.get('description', '')}\n\n{tags_str} #Shorts".strip()
    tt_caption = f"{rec['title']} {tags_str}".strip()

    post_info = (
        f"=== YOUTUBE SHORTS ===\n"
        f"Title: {rec['title']}\n"
        f"Scheduled At: {rec.get('scheduled_at') or 'Ngay lap tuc'}\n"
        f"Description:\n{yt_caption}\n\n"
        f"=== TIKTOK ===\n"
        f"Caption:\n{tt_caption}\n"
    )
    (dest / "post_info.txt").write_text(post_info, encoding="utf-8")

    update_video_fields(video_id, export_dir=str(dest))
    log_activity(video_id, "export_approved", f"Exported package to {dest}")
    return dest


def authenticate_youtube_interactive(channel_id: str | None = None) -> Path:
    """Run local OAuth2 browser consent flow once and save per-channel token JSON."""
    from google_auth_oauthlib.flow import InstalledAppFlow

    if not YOUTUBE_CLIENT_SECRET.exists():
        raise FileNotFoundError(
            f"Chưa có file {YOUTUBE_CLIENT_SECRET}. "
            "Hãy tải OAuth 2.0 Client ID (Desktop App) từ Google Cloud Console và lưu vào đường dẫn này."
        )
    flow = InstalledAppFlow.from_client_secrets_file(str(YOUTUBE_CLIENT_SECRET), YOUTUBE_SCOPES)
    creds = flow.run_local_server(port=0)
    CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)
    target = (CREDENTIALS_DIR / f"yt_{channel_id}_token.json") if channel_id else YOUTUBE_TOKEN_FILE
    target.write_text(creds.to_json(), encoding="utf-8")
    return target


def upload_to_youtube(video_id: str, privacy_status: str = "private") -> dict[str, Any]:
    """Upload an approved video to its exact YouTube channel using official YouTube Data API v3."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    rec = get_video(video_id)
    if not rec:
        raise ValueError(f"Video not found: {video_id}")

    video_path = Path(rec["video_path"])
    if not video_path.exists():
        raise FileNotFoundError(f"Video file missing: {video_path}")

    ch_id = (rec.get("channel_id") or "").strip()
    token_file = _youtube_token_path(ch_id)
    if not token_file.exists():
        return {
            "ok": False,
            "needs_setup": True,
            "message": (
                f"Chưa cấp quyền OAuth cho kênh `{ch_id or 'default'}`. "
                f"Đặt file OAuth vào {YOUTUBE_CLIENT_SECRET} rồi chạy `python -m app.cli auth-youtube --channel {ch_id or 'yt_truyen_1'}`."
            ),
        }

    creds = Credentials.from_authorized_user_file(str(token_file), YOUTUBE_SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token_file.write_text(creds.to_json(), encoding="utf-8")

    youtube = build("youtube", "v3", credentials=creds)

    tags = [t.lstrip("#") for t in (rec.get("hashtags") or [])]
    tags_str = " ".join(f"#{t}" for t in tags)
    is_short = rec.get("format") == "vertical_9x16" and float(rec.get("duration_sec") or 0) <= 60.5
    title = rec["title"][:95]
    if is_short and "#Shorts" not in title and "#shorts" not in title:
        title = f"{title} #Shorts"[:100]

    description = f"{rec.get('description', '').strip()}\n\n{tags_str}".strip()
    if is_short and "#Shorts" not in description:
        description = f"{description}\n#Shorts".strip()

    status_body: dict[str, Any] = {
        "privacyStatus": privacy_status,
        "selfDeclaredMadeForKids": False,
    }
    scheduled_at = (rec.get("scheduled_at") or "").strip()
    if scheduled_at:
        status_body["privacyStatus"] = "private"
        status_body["publishAt"] = scheduled_at

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags[:15],
            "categoryId": "27",  # Education / Knowledge default
            "defaultLanguage": rec.get("language", "vi"),
        },
        "status": status_body,
    }

    media = MediaFileUpload(str(video_path), chunksize=4 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = request.next_chunk()

    yt_id = response["id"]

    # Optional thumbnail upload
    thumb_path = Path(rec.get("thumbnail_path") or "")
    if thumb_path.exists():
        try:
            youtube.thumbnails().set(
                videoId=yt_id,
                media_body=MediaFileUpload(str(thumb_path), mimetype="image/png"),
            ).execute()
        except Exception:
            pass  # Unverified channels may not support custom thumbnails yet

    update_video_fields(
        video_id,
        youtube_video_id=yt_id,
        youtube_status="uploaded",
        status="published",
    )
    log_activity(video_id, "youtube_uploaded", f"https://youtube.com/shorts/{yt_id}")
    return {
        "ok": True,
        "youtube_video_id": yt_id,
        "url": f"https://youtube.com/shorts/{yt_id}" if is_short else f"https://youtu.be/{yt_id}",
    }


def upload_to_tiktok(video_id: str) -> dict[str, Any]:
    """Upload approved video to TikTok Creator Inbox (Draft) via official TikTok Content Posting API."""
    rec = get_video(video_id)
    if not rec:
        raise ValueError(f"Video not found: {video_id}")

    video_path = Path(rec["video_path"])
    if not video_path.exists():
        raise FileNotFoundError(f"Video file missing: {video_path}")

    token = _load_tiktok_token()
    if not token:
        export_dir = export_approved_package(video_id)
        update_video_fields(video_id, tiktok_status="exported_ready")
        return {
            "ok": False,
            "needs_setup": True,
            "export_dir": str(export_dir),
            "message": (
                "Chưa cấu hình TikTok Content Posting API (`credentials/tiktok_config.json`). "
                f"Hệ thống đã xuất sẵn gói video + caption tại: {export_dir}"
            ),
        }

    file_bytes = video_path.read_bytes()
    file_size = len(file_bytes)

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=UTF-8",
    }
    init_payload = {
        "source_info": {
            "source": "FILE_UPLOAD",
            "video_size": file_size,
            "chunk_size": file_size,
            "total_chunk_count": 1,
        }
    }

    with httpx.Client(timeout=120.0) as client:
        init_res = client.post(
            "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/",
            headers=headers,
            json=init_payload,
        )
        init_data = init_res.json()
        if init_res.status_code >= 400 or init_data.get("error", {}).get("code", "ok") != "ok":
            err = init_data.get("error", {}).get("message") or init_res.text
            log_activity(video_id, "tiktok_error", str(err))
            return {"ok": False, "message": f"TikTok API lỗi: {err}"}

        upload_url = init_data["data"]["upload_url"]
        publish_id = init_data["data"]["publish_id"]

        put_res = client.put(
            upload_url,
            content=file_bytes,
            headers={
                "Content-Type": "video/mp4",
                "Content-Length": str(file_size),
                "Content-Range": f"bytes 0-{file_size - 1}/{file_size}",
            },
        )
        if put_res.status_code >= 400:
            log_activity(video_id, "tiktok_error", put_res.text[:500])
            return {"ok": False, "message": f"Upload TikTok thất bại ({put_res.status_code})"}

    update_video_fields(
        video_id,
        tiktok_publish_id=publish_id,
        tiktok_status="sent_to_inbox",
    )
    log_activity(video_id, "tiktok_uploaded", f"publish_id={publish_id}")
    return {
        "ok": True,
        "publish_id": publish_id,
        "message": "Đã gửi video vào Hộp thư Nháp (Creator Inbox) trên ứng dụng TikTok của bạn!",
    }

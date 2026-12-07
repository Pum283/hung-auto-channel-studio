from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "studio.db"


def utc_now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _ensure_columns(conn: sqlite3.Connection, table: str, cols: dict[str, str]) -> None:
    existing = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    for col, col_def in cols.items():
        if col not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_def}")


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS videos (
                id TEXT PRIMARY KEY,
                channel_id TEXT DEFAULT '',
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                hashtags TEXT DEFAULT '[]',
                niche TEXT DEFAULT 'general',
                format TEXT DEFAULT 'vertical_9x16',
                language TEXT DEFAULT 'vi',
                voice TEXT DEFAULT 'vi-VN-NamMinhNeural',
                script_json TEXT DEFAULT '{}',
                video_path TEXT DEFAULT '',
                thumbnail_path TEXT DEFAULT '',
                export_dir TEXT DEFAULT '',
                duration_sec REAL DEFAULT 0.0,
                status TEXT DEFAULT 'draft',
                review_notes TEXT DEFAULT '',
                qa_score INTEGER DEFAULT 0,
                qa_status TEXT DEFAULT 'unchecked',
                qa_report_json TEXT DEFAULT '{}',
                scheduled_at TEXT DEFAULT '',
                youtube_video_id TEXT DEFAULT '',
                youtube_status TEXT DEFAULT 'not_uploaded',
                tiktok_publish_id TEXT DEFAULT '',
                tiktok_status TEXT DEFAULT 'not_uploaded',
                drive_sync_status TEXT DEFAULT 'not_synced',
                drive_file_url TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS channels (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                handle TEXT DEFAULT '',
                platform TEXT DEFAULT 'YouTube + TikTok',
                language TEXT DEFAULT 'vi',
                niche TEXT DEFAULT '',
                target_audience TEXT DEFAULT '',
                content_pillars TEXT DEFAULT '[]',
                voice TEXT DEFAULT 'vi-VN-NamMinhNeural',
                posting_schedule TEXT DEFAULT '',
                monetization_plan TEXT DEFAULT '',
                status TEXT DEFAULT 'proposed',
                blueprint_path TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS market_trends (
                id TEXT PRIMARY KEY,
                topic TEXT NOT NULL,
                niche TEXT DEFAULT '',
                platform TEXT DEFAULT 'YouTube Shorts & TikTok',
                hook_idea TEXT DEFAULT '',
                why_it_works TEXT DEFAULT '',
                potential_score INTEGER DEFAULT 80,
                source_url TEXT DEFAULT '',
                status TEXT DEFAULT 'new',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS analytics_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                platform TEXT NOT NULL,
                video_id TEXT DEFAULT '',
                channel_id TEXT DEFAULT '',
                views INTEGER DEFAULT 0,
                likes INTEGER DEFAULT 0,
                comments INTEGER DEFAULT 0,
                shares INTEGER DEFAULT 0,
                avg_view_duration_sec REAL DEFAULT 0.0,
                retention_pct REAL DEFAULT 0.0,
                ctr_pct REAL DEFAULT 0.0,
                subs_gained INTEGER DEFAULT 0,
                notes TEXT DEFAULT '',
                recorded_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id TEXT,
                action TEXT NOT NULL,
                detail TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );
            """
        )
        # Safe migrations for pre-existing studio.db migrated from scratch
        _ensure_columns(
            conn,
            "videos",
            {
                "channel_id": "TEXT DEFAULT ''",
                "qa_score": "INTEGER DEFAULT 0",
                "qa_status": "TEXT DEFAULT 'unchecked'",
                "qa_report_json": "TEXT DEFAULT '{}'",
                "drive_sync_status": "TEXT DEFAULT 'not_synced'",
                "drive_file_url": "TEXT DEFAULT ''",
            },
        )


def log_activity(video_id: str | None, action: str, detail: str = "") -> None:
    init_db()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO activity_logs (video_id, action, detail, created_at) VALUES (?, ?, ?, ?)",
            (video_id, action, detail, utc_now()),
        )


def _row_to_video(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    d = dict(row)
    for k, target, default in [
        ("hashtags", "hashtags", []),
        ("script_json", "script", {}),
        ("qa_report_json", "qa_report", {}),
    ]:
        try:
            d[target] = json.loads(d.get(k) or json.dumps(default))
        except Exception:
            d[target] = default
    return d


def upsert_video(record: dict[str, Any]) -> dict[str, Any]:
    init_db()
    now = utc_now()
    hashtags_str = (
        json.dumps(record.get("hashtags", []), ensure_ascii=False)
        if isinstance(record.get("hashtags"), list)
        else str(record.get("hashtags") or "[]")
    )
    script_str = (
        json.dumps(record.get("script_json", {}), ensure_ascii=False)
        if isinstance(record.get("script_json"), (dict, list))
        else str(record.get("script_json") or "{}")
    )
    qa_str = (
        json.dumps(record.get("qa_report_json", {}), ensure_ascii=False)
        if isinstance(record.get("qa_report_json"), (dict, list))
        else str(record.get("qa_report_json") or "{}")
    )

    with get_conn() as conn:
        existing = conn.execute("SELECT id, created_at FROM videos WHERE id = ?", (record["id"],)).fetchone()
        created_at = existing["created_at"] if existing else now
        conn.execute(
            """
            INSERT INTO videos (
                id, channel_id, title, description, hashtags, niche, format, language, voice,
                script_json, video_path, thumbnail_path, export_dir, duration_sec,
                status, review_notes, qa_score, qa_status, qa_report_json, scheduled_at,
                youtube_video_id, youtube_status, tiktok_publish_id, tiktok_status,
                drive_sync_status, drive_file_url, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                channel_id=excluded.channel_id,
                title=excluded.title,
                description=excluded.description,
                hashtags=excluded.hashtags,
                niche=excluded.niche,
                format=excluded.format,
                language=excluded.language,
                voice=excluded.voice,
                script_json=excluded.script_json,
                video_path=excluded.video_path,
                thumbnail_path=excluded.thumbnail_path,
                export_dir=excluded.export_dir,
                duration_sec=excluded.duration_sec,
                status=excluded.status,
                review_notes=excluded.review_notes,
                qa_score=excluded.qa_score,
                qa_status=excluded.qa_status,
                qa_report_json=excluded.qa_report_json,
                scheduled_at=excluded.scheduled_at,
                youtube_video_id=excluded.youtube_video_id,
                youtube_status=excluded.youtube_status,
                tiktok_publish_id=excluded.tiktok_publish_id,
                tiktok_status=excluded.tiktok_status,
                drive_sync_status=excluded.drive_sync_status,
                drive_file_url=excluded.drive_file_url,
                updated_at=excluded.updated_at
            """,
            (
                record["id"],
                record.get("channel_id", ""),
                record.get("title", "Untitled"),
                record.get("description", ""),
                hashtags_str,
                record.get("niche", "general"),
                record.get("format", "vertical_9x16"),
                record.get("language", "vi"),
                record.get("voice", "vi-VN-NamMinhNeural"),
                script_str,
                record.get("video_path", ""),
                record.get("thumbnail_path", ""),
                record.get("export_dir", ""),
                float(record.get("duration_sec", 0.0)),
                record.get("status", "pending_review"),
                record.get("review_notes", ""),
                int(record.get("qa_score", 0)),
                record.get("qa_status", "unchecked"),
                qa_str,
                record.get("scheduled_at", ""),
                record.get("youtube_video_id", ""),
                record.get("youtube_status", "not_uploaded"),
                record.get("tiktok_publish_id", ""),
                record.get("tiktok_status", "not_uploaded"),
                record.get("drive_sync_status", "not_synced"),
                record.get("drive_file_url", ""),
                created_at,
                now,
            ),
        )
    return get_video(record["id"])  # type: ignore[return-value]


def get_video(video_id: str) -> dict[str, Any] | None:
    init_db()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM videos WHERE id = ?", (video_id,)).fetchone()
    return _row_to_video(row)


def list_videos(status: str | None = None) -> list[dict[str, Any]]:
    init_db()
    with get_conn() as conn:
        if status:
            rows = conn.execute("SELECT * FROM videos WHERE status = ? ORDER BY created_at DESC", (status,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM videos ORDER BY created_at DESC").fetchall()
    return [_row_to_video(r) for r in rows if r is not None]  # type: ignore[misc]


def update_video_fields(video_id: str, **fields: Any) -> dict[str, Any] | None:
    init_db()
    if not fields:
        return get_video(video_id)
    for k in ("hashtags", "qa_report_json", "script_json"):
        if k in fields and isinstance(fields[k], (list, dict)):
            fields[k] = json.dumps(fields[k], ensure_ascii=False)
    fields["updated_at"] = utc_now()
    cols = ", ".join(f"{k} = ?" for k in fields)
    vals = list(fields.values()) + [video_id]
    with get_conn() as conn:
        conn.execute(f"UPDATE videos SET {cols} WHERE id = ?", vals)
    return get_video(video_id)


# ---------- Channels (Strategy Department) ----------

def upsert_channel(ch: dict[str, Any]) -> dict[str, Any]:
    init_db()
    now = utc_now()
    pillars = ch.get("content_pillars", [])
    pillars_str = json.dumps(pillars, ensure_ascii=False) if isinstance(pillars, list) else str(pillars)
    with get_conn() as conn:
        existing = conn.execute("SELECT id, created_at FROM channels WHERE id = ?", (ch["id"],)).fetchone()
        created_at = existing["created_at"] if existing else now
        conn.execute(
            """
            INSERT INTO channels (
                id, name, handle, platform, language, niche, target_audience, content_pillars,
                voice, posting_schedule, monetization_plan, status, blueprint_path, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name=excluded.name,
                handle=excluded.handle,
                platform=excluded.platform,
                language=excluded.language,
                niche=excluded.niche,
                target_audience=excluded.target_audience,
                content_pillars=excluded.content_pillars,
                voice=excluded.voice,
                posting_schedule=excluded.posting_schedule,
                monetization_plan=excluded.monetization_plan,
                status=excluded.status,
                blueprint_path=excluded.blueprint_path,
                updated_at=excluded.updated_at
            """,
            (
                ch["id"],
                ch["name"],
                ch.get("handle", ""),
                ch.get("platform", "YouTube + TikTok"),
                ch.get("language", "vi"),
                ch.get("niche", ""),
                ch.get("target_audience", ""),
                pillars_str,
                ch.get("voice", "vi-VN-NamMinhNeural"),
                ch.get("posting_schedule", ""),
                ch.get("monetization_plan", ""),
                ch.get("status", "proposed"),
                ch.get("blueprint_path", ""),
                created_at,
                now,
            ),
        )
    return get_channel(ch["id"])  # type: ignore[return-value]


def get_channel(channel_id: str) -> dict[str, Any] | None:
    init_db()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM channels WHERE id = ?", (channel_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    try:
        d["content_pillars"] = json.loads(d.get("content_pillars") or "[]")
    except Exception:
        d["content_pillars"] = []
    return d


def list_channels() -> list[dict[str, Any]]:
    init_db()
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM channels ORDER BY status ASC, created_at DESC").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        try:
            d["content_pillars"] = json.loads(d.get("content_pillars") or "[]")
        except Exception:
            d["content_pillars"] = []
        out.append(d)
    return out


def update_channel_status(channel_id: str, status: str) -> dict[str, Any] | None:
    init_db()
    with get_conn() as conn:
        conn.execute("UPDATE channels SET status = ?, updated_at = ? WHERE id = ?", (status, utc_now(), channel_id))
    log_activity(None, "channel_status", f"{channel_id} -> {status}")
    return get_channel(channel_id)


# ---------- Market Trends (Research Department) ----------

def upsert_trend(tr: dict[str, Any]) -> dict[str, Any]:
    init_db()
    now = utc_now()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO market_trends (
                id, topic, niche, platform, hook_idea, why_it_works, potential_score, source_url, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                topic=excluded.topic,
                niche=excluded.niche,
                platform=excluded.platform,
                hook_idea=excluded.hook_idea,
                why_it_works=excluded.why_it_works,
                potential_score=excluded.potential_score,
                source_url=excluded.source_url,
                status=excluded.status
            """,
            (
                tr["id"],
                tr["topic"],
                tr.get("niche", ""),
                tr.get("platform", "YouTube Shorts & TikTok"),
                tr.get("hook_idea", ""),
                tr.get("why_it_works", ""),
                int(tr.get("potential_score", 80)),
                tr.get("source_url", ""),
                tr.get("status", "new"),
                now,
            ),
        )
        row = conn.execute("SELECT * FROM market_trends WHERE id = ?", (tr["id"],)).fetchone()
    return dict(row)


def list_trends(status: str | None = None) -> list[dict[str, Any]]:
    init_db()
    with get_conn() as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM market_trends WHERE status = ? ORDER BY potential_score DESC, created_at DESC",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM market_trends ORDER BY potential_score DESC, created_at DESC"
            ).fetchall()
    return [dict(r) for r in rows]


def update_trend_status(trend_id: str, status: str) -> dict[str, Any] | None:
    init_db()
    with get_conn() as conn:
        conn.execute("UPDATE market_trends SET status = ? WHERE id = ?", (status, trend_id))
        row = conn.execute("SELECT * FROM market_trends WHERE id = ?", (trend_id,)).fetchone()
    log_activity(None, "trend_status", f"{trend_id} -> {status}")
    return dict(row) if row else None


# ---------- Analytics Snapshots (Growth Department) ----------

def add_analytics_snapshot(snap: dict[str, Any]) -> dict[str, Any]:
    init_db()
    now = utc_now()
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO analytics_snapshots (
                platform, video_id, channel_id, views, likes, comments, shares,
                avg_view_duration_sec, retention_pct, ctr_pct, subs_gained, notes, recorded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                snap.get("platform", "youtube"),
                snap.get("video_id", ""),
                snap.get("channel_id", ""),
                int(snap.get("views", 0)),
                int(snap.get("likes", 0)),
                int(snap.get("comments", 0)),
                int(snap.get("shares", 0)),
                float(snap.get("avg_view_duration_sec", 0.0)),
                float(snap.get("retention_pct", 0.0)),
                float(snap.get("ctr_pct", 0.0)),
                int(snap.get("subs_gained", 0)),
                snap.get("notes", ""),
                now,
            ),
        )
        row = conn.execute("SELECT * FROM analytics_snapshots WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


def list_analytics(limit: int = 50) -> list[dict[str, Any]]:
    init_db()
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM analytics_snapshots ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def list_logs(limit: int = 40) -> list[dict[str, Any]]:
    init_db()
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM activity_logs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]

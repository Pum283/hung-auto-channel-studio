from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from app.analytics import get_performance_summary, sync_youtube_stats
from app.db import (
    init_db,
    list_channels,
    list_trends,
    list_videos,
    update_video_fields,
    upsert_channel,
    upsert_trend,
)
from app.publisher import (
    authenticate_youtube_interactive,
    export_approved_package,
    get_credentials_status,
    upload_to_tiktok,
    upload_to_youtube,
)
from app.qa import run_qa_check
from app.renderer import render_from_json_file


def main() -> None:
    init_db()
    parser = argparse.ArgumentParser(description="Hung Media Auto Studio CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_render = sub.add_parser("render", help="Render a video from JSON job + run auto QA")
    p_render.add_argument("job_file", type=str)

    p_qa = sub.add_parser("qa", help="Run automated internal QA on a video")
    p_qa.add_argument("video_id", type=str)

    p_list = sub.add_parser("list", help="List videos")
    p_list.add_argument("--status", type=str, default=None)

    p_approve = sub.add_parser("approve", help="Approve video & export package")
    p_approve.add_argument("video_id", type=str)

    p_pub = sub.add_parser("publish", help="Publish approved video")
    p_pub.add_argument("video_id", type=str)
    p_pub.add_argument("--platform", choices=["youtube", "tiktok", "all"], default="all")
    p_pub.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")

    p_seed = sub.add_parser("import-research", help="Import channels & trends JSON into SQLite")
    p_seed.add_argument("json_file", type=str)

    sub.add_parser("sync-analytics", help="Sync YouTube video stats")
    p_auth = sub.add_parser("auth-youtube", help="OAuth2 setup for YouTube Data API v3 (per channel)")
    p_auth.add_argument("--channel", type=str, default=None, help="Channel ID (e.g. yt_truyen_1, yt_us_mil_4, yt_us_mil_1)")
    sub.add_parser("status", help="Studio status summary")

    p_serve = sub.add_parser("serve", help="Run Trung Tâm Điều Hành web dashboard")
    p_serve.add_argument("--host", type=str, default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8787)

    args = parser.parse_args()

    if args.command == "render":
        rec = render_from_json_file(Path(args.job_file))
        print(json.dumps(rec, ensure_ascii=False, indent=2))
    elif args.command == "qa":
        print(json.dumps(run_qa_check(args.video_id), ensure_ascii=False, indent=2))
    elif args.command == "list":
        for v in list_videos(status=args.status):
            print(
                f"[{v['status']:17s}] QA:{v['qa_score']:3d} | {v['id']} | {v['duration_sec']:5.1f}s | {v['title']}"
                + (f" | Notes: {v['review_notes']}" if v.get("review_notes") else "")
            )
    elif args.command == "approve":
        update_video_fields(args.video_id, status="approved")
        dest = export_approved_package(args.video_id)
        print(f"Approved {args.video_id} -> {dest}")
    elif args.command == "publish":
        if args.platform in {"youtube", "all"}:
            print("YouTube:", json.dumps(upload_to_youtube(args.video_id, privacy_status=args.privacy), ensure_ascii=False))
        if args.platform in {"tiktok", "all"}:
            print("TikTok:", json.dumps(upload_to_tiktok(args.video_id), ensure_ascii=False))
    elif args.command == "import-research":
        data = json.loads(Path(args.json_file).read_text(encoding="utf-8"))
        ch_count = 0
        tr_count = 0
        for ch in data.get("channels", []):
            upsert_channel(ch)
            ch_count += 1
        for tr in data.get("trends", []):
            upsert_trend(tr)
            tr_count += 1
        print(f"Imported {ch_count} channels and {tr_count} trends into studio.db")
    elif args.command == "sync-analytics":
        print(json.dumps(sync_youtube_stats(), ensure_ascii=False, indent=2))
    elif args.command == "auth-youtube":
        tok = authenticate_youtube_interactive(channel_id=args.channel)
        print(f"Saved YouTube token: {tok}")
    elif args.command == "status":
        print(
            json.dumps(
                {
                    "videos": len(list_videos()),
                    "channels": len(list_channels()),
                    "trends": len(list_trends()),
                    "analytics": get_performance_summary(),
                    "credentials": get_credentials_status(),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    elif args.command == "serve":
        import uvicorn

        uvicorn.run("app.server:app", host=args.host, port=args.port, reload=False)


if __name__ == "__main__":
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()

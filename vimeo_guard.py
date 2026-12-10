#!/usr/bin/env python3
import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import requests

API_BASE = "https://api.vimeo.com"
TOKEN = os.getenv("VIMEO_TOKEN")
BASELINE_FILE = "vimeo_baseline.json"
SKIPPED_LOG = "skipped_password_videos.log"

if not TOKEN:
    sys.exit("Error: VIMEO_TOKEN environment variable is not set.")

SESSION = requests.Session()
SESSION.headers.update({
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/vnd.vimeo.*+json;version=3.4",
    "Content-Type": "application/json",
})


def parse_reset_wait(reset_header):
    """Calculate seconds to wait from Vimeo's X-RateLimit-Reset header."""
    if not reset_header:
        return 60
    try:
        reset_dt = datetime.fromisoformat(reset_header.replace("Z", "+00:00"))
        wait = int((reset_dt - datetime.now(timezone.utc)).total_seconds()) + 5
        return max(wait, 10)
    except ValueError:
        return 60


def api_request(method, url, **kwargs):
    """Wrapper with automatic Vimeo rate-limit (429) backoff."""
    while True:
        resp = SESSION.request(method, url, **kwargs)
        if resp.status_code == 429:
            wait = parse_reset_wait(resp.headers.get("X-RateLimit-Reset"))
            print(f"[Rate Limit] Pausing for {wait}s until quota resets...", file=sys.stderr)
            time.sleep(wait)
            continue
        resp.raise_for_status()
        return resp


def snapshot(output_file):
    """Fetch all videos and save their current privacy settings as a baseline."""
    videos = {}
    url = f"{API_BASE}/me/videos?per_page=100&fields=uri,name,link,privacy.view,privacy.embed"
    page = 1

    while url:
        resp = api_request("GET", url).json()
        for item in resp.get("data", []):
            vid_id = item["uri"].split("/")[-1]
            videos[vid_id] = {
                "name": item.get("name", "Untitled"),
                "link": item.get("link", ""),
                "view": item.get("privacy", {}).get("view"),
                "embed": item.get("privacy", {}).get("embed"),
            }
        print(f"Fetched page {page} ({len(videos)} videos logged)...")
        next_path = resp.get("paging", {}).get("next")
        url = f"{API_BASE}{next_path}" if next_path else None
        page += 1

    payload = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "total_videos": len(videos),
        "videos": videos,
    }
    with open(output_file, "w") as f:
        json.dump(payload, f, indent=2)

    pw_count = sum(1 for v in videos.values() if v["view"] == "password")
    print(f"Done. Saved {len(videos)} videos to {output_file} ({pw_count} password-protected).")


def update_video(vid_id, target_view, dry_run=False):
    if dry_run:
        return (vid_id, "dry-run")
    # Including ?fields=uri keeps the request on Vimeo's higher rate-limit tier
    url = f"{API_BASE}/videos/{vid_id}?fields=uri"
    api_request("PATCH", url, json={"privacy": {"view": target_view}})
    return (vid_id, "ok")


def bulk_apply(baseline_file, target_view=None, restore=False, workers=5, dry_run=False):
    if not os.path.exists(baseline_file):
        sys.exit(f"Error: Baseline file '{baseline_file}' not found. Take a snapshot first.")

    with open(baseline_file, "r") as f:
        data = json.load(f)

    videos = data["videos"]
    tasks = []
    skipped_pw = []

    for vid_id, info in videos.items():
        # Skip password-protected videos in BOTH bulk set and restore
        if info.get("view") == "password":
            skipped_pw.append((vid_id, info["name"], info.get("link", "")))
            continue
        desired = info["view"] if restore else target_view
        tasks.append((vid_id, desired))

    # Write or clear the skipped log so old runs don't linger
    if skipped_pw:
        with open(SKIPPED_LOG, "w") as log:
            log.write(f"Skipped Password-Protected Videos ({datetime.now(timezone.utc).isoformat()})\n")
            log.write("=" * 65 + "\n")
            for vid_id, name, link in skipped_pw:
                log.write(f"[{vid_id}] {name} | {link}\n")
    elif os.path.exists(SKIPPED_LOG):
        os.remove(SKIPPED_LOG)

    total = len(tasks)
    done = 0
    action = "RESTORE" if restore else f"BULK SET -> {target_view}"
    mode = " [DRY RUN]" if dry_run else ""
    print(f"Starting {action}{mode} for {total} videos (Skipped {len(skipped_pw)} password-protected)...")

    if total == 0:
        print("No eligible videos to update.")
        return

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(update_video, vid, view, dry_run): vid for vid, view in tasks}
        for future in as_completed(futures):
            vid_id = futures[future]
            try:
                future.result()
                done += 1
                if done % 25 == 0 or done == total:
                    print(f"Progress: {done}/{total} ({int(done / total * 100)}%)")
            except Exception as e:
                print(f"[ERROR] Video {vid_id}: {e}", file=sys.stderr)

    if skipped_pw:
        print(f"Note: {len(skipped_pw)} password-protected videos were untouched. See {SKIPPED_LOG}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Vimeo Library Privacy Manager")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_snap = sub.add_parser("snapshot", help="Save current privacy settings as baseline")
    p_snap.add_argument("-o", "--output", default=BASELINE_FILE)

    p_lock = sub.add_parser("set", help="Bulk change all videos in baseline to one privacy setting")
    p_lock.add_argument("privacy", choices=["nobody", "unlisted", "anybody", "disable", "contacts"])
    p_lock.add_argument("-f", "--file", default=BASELINE_FILE)
    p_lock.add_argument("--workers", type=int, default=5)
    p_lock.add_argument("--dry-run", action="store_true")

    p_rest = sub.add_parser("restore", help="Restore all videos to their baseline privacy settings")
    p_rest.add_argument("-f", "--file", default=BASELINE_FILE)
    p_rest.add_argument("--workers", type=int, default=5)
    p_rest.add_argument("--dry-run", action="store_true")

    args = parser.parse_args()
    if args.cmd == "snapshot":
        snapshot(args.output)
    elif args.cmd == "set":
        bulk_apply(args.file, target_view=args.privacy, workers=args.workers, dry_run=args.dry_run)
    elif args.cmd == "restore":
        bulk_apply(args.file, restore=True, workers=args.workers, dry_run=args.dry_run)

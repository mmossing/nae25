#!/usr/bin/env python3
"""Preview or apply Strava activity title updates for specific activity IDs.

Needs a token with the `activity:write` scope. Auth comes from scripts/strava_auth.py (shared token file
~/.strava_mcp_token.json). Run from the repo root: python -m scripts.processing.strava_rename_activity --rename ID=Title

Ported 2026-12-19 from branch mac-may-2026 (tag archive/mac-may-2026-scaffold), which used the older strava_client.py.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path
from urllib.parse import quote

import httpx

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.strava_auth import get_access_token


ACTIVITY_URL_TEMPLATE = "https://www.strava.com/api/v3/activities/{activity_id}"


def parse_rename_pair(raw: str) -> tuple[int, str]:
    if "=" not in raw:
        raise argparse.ArgumentTypeError(
            "Rename values must look like 12345678901=New activity title"
        )

    activity_id_raw, new_title = raw.split("=", 1)
    activity_id_raw = activity_id_raw.strip()
    new_title = new_title.strip()

    if not activity_id_raw.isdigit():
        raise argparse.ArgumentTypeError(f"Invalid activity id: {activity_id_raw}")
    if not new_title:
        raise argparse.ArgumentTypeError("New title cannot be empty")

    return int(activity_id_raw), new_title


def http_json(url: str, method: str = "GET", headers: dict | None = None):
    r = httpx.request(method, url, headers=headers or {}, timeout=30)
    r.raise_for_status()
    return r.json()


def fetch_activity(access_token: str, activity_id: int) -> dict:
    headers = {"Authorization": f"Bearer {access_token}"}
    url = ACTIVITY_URL_TEMPLATE.format(activity_id=activity_id)
    data = http_json(url, headers=headers)
    if not isinstance(data, dict):
        raise RuntimeError(f"Unexpected activity response format for activity {activity_id}")
    return data


def rename_activity(access_token: str, activity_id: int, new_title: str) -> dict:
    headers = {"Authorization": f"Bearer {access_token}"}
    encoded_title = quote(new_title, safe="")
    url = f"{ACTIVITY_URL_TEMPLATE.format(activity_id=activity_id)}?name={encoded_title}"
    data = http_json(url, method="PUT", headers=headers)
    if not isinstance(data, dict):
        raise RuntimeError(f"Unexpected update response format for activity {activity_id}")
    return data


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Preview or update Strava activity titles for specific activities."
    )
    parser.add_argument(
        "--rename",
        action="append",
        type=parse_rename_pair,
        required=True,
        metavar="ACTIVITY_ID=TITLE",
        help="Activity id and new title. Repeat this flag for multiple renames.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply the title changes. Without this flag the script only previews them.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    access_token = asyncio.run(get_access_token())

    for activity_id, new_title in args.rename:
        current = fetch_activity(access_token, activity_id)
        current_title = current.get("name", "")
        start_date = current.get("start_date_local") or current.get("start_date") or "unknown"

        if not args.apply:
            print(
                f"[dry-run] {activity_id}: {current_title!r} -> {new_title!r} "
                f"({start_date})"
            )
            continue

        updated = rename_activity(access_token, activity_id, new_title)
        updated_title = updated.get("name", "")
        print(f"Updated {activity_id}: {current_title!r} -> {updated_title!r}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

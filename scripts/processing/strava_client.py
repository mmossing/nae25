#!/usr/bin/env python3
"""Fetch Strava activity, stream, and GPX data using env-based auth."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, time, timezone
from pathlib import Path
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


TOKEN_URL = "https://www.strava.com/oauth/token"
ACTIVITIES_URL = "https://www.strava.com/api/v3/athlete/activities"
STREAMS_URL_TEMPLATE = "https://www.strava.com/api/v3/activities/{activity_id}/streams"
GPX_URL_TEMPLATE = "https://www.strava.com/api/v3/activities/{activity_id}/export_gpx"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV_PATH = PROJECT_ROOT / ".env"
DEFAULT_ACTIVITY_DIR = PROJECT_ROOT / "data" / "raw" / "strava" / "activities"
DEFAULT_STREAM_DIR = PROJECT_ROOT / "data" / "raw" / "strava" / "streams"
DEFAULT_GPX_DIR = PROJECT_ROOT / "assets" / "gpx"
DEFAULT_STREAM_KEYS = "latlng,altitude,distance,time,moving,grade_smooth"
REQUIRED_ENV_VARS = (
    "STRAVA_CLIENT_ID",
    "STRAVA_CLIENT_SECRET",
    "STRAVA_REFRESH_TOKEN",
)
ENV_FALLBACKS = {
    "STRAVA_CLIENT_ID": ("CLIENT_ID",),
    "STRAVA_CLIENT_SECRET": ("CLIENT_SECRET",),
    "STRAVA_REFRESH_TOKEN": ("REFRESH_TOKEN",),
}


def load_dotenv(path: str | Path = DEFAULT_ENV_PATH) -> None:
    """Load simple KEY=VALUE pairs into the process environment."""
    env_path = Path(path)
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and (key not in os.environ or not os.environ[key]):
            os.environ[key] = value


def require_env(var_names: Iterable[str]) -> dict[str, str]:
    values: dict[str, str] = {}
    missing: list[str] = []
    for name in var_names:
        value = os.getenv(name)
        if not value:
            for fallback_name in ENV_FALLBACKS.get(name, ()):
                fallback_value = os.getenv(fallback_name)
                if fallback_value:
                    value = fallback_value
                    break
        if value:
            values[name] = value
        else:
            missing.append(name)
    if missing:
        raise RuntimeError(
            "Missing required environment variables: " + ", ".join(sorted(missing))
        )
    return values


def parse_date_bound(raw: str, *, is_end: bool) -> datetime:
    """Parse YYYY-MM-DD or ISO datetime strings into UTC datetimes."""
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"Invalid date value: {raw}") from exc

    if "T" not in raw:
        dt = datetime.combine(
            dt.date(),
            time(23, 59, 59) if is_end else time(0, 0, 0),
        )

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)

    return dt.astimezone(timezone.utc)


def parse_datetime(raw: str | None) -> datetime | None:
    if not raw:
        return None
    parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def http_json(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    data: dict[str, str] | None = None,
) -> dict | list:
    encoded = None
    request_headers = {"Accept": "application/json"}
    if headers:
        request_headers.update(headers)

    if data is not None:
        encoded = urlencode(data).encode("utf-8")
        request_headers["Content-Type"] = "application/x-www-form-urlencoded"

    request = Request(url, data=encoded, headers=request_headers, method=method)

    try:
        with urlopen(request) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Strava API request failed: {exc.code} {exc.reason}: {body}"
        ) from exc
    except URLError as exc:
        raise RuntimeError(f"Network error talking to Strava: {exc.reason}") from exc


def http_bytes(
    url: str,
    *,
    headers: dict[str, str] | None = None,
) -> bytes:
    request_headers = {}
    if headers:
        request_headers.update(headers)

    request = Request(url, headers=request_headers, method="GET")

    try:
        with urlopen(request) as response:
            return response.read()
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Strava API request failed: {exc.code} {exc.reason}: {body}"
        ) from exc
    except URLError as exc:
        raise RuntimeError(f"Network error talking to Strava: {exc.reason}") from exc


def refresh_access_token() -> str:
    creds = require_env(REQUIRED_ENV_VARS)
    payload = {
        "client_id": creds["STRAVA_CLIENT_ID"],
        "client_secret": creds["STRAVA_CLIENT_SECRET"],
        "refresh_token": creds["STRAVA_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }
    response = http_json(TOKEN_URL, method="POST", data=payload)
    access_token = response.get("access_token")
    if not access_token:
        raise RuntimeError(
            "Strava token refresh succeeded but no access_token was returned"
        )
    return access_token


def fetch_activities(
    access_token: str,
    *,
    start_date: str,
    end_date: str,
    name_prefix: str | None = None,
    per_page: int = 200,
) -> list[dict]:
    start_dt = parse_date_bound(start_date, is_end=False)
    end_dt = parse_date_bound(end_date, is_end=True)
    headers = {"Authorization": f"Bearer {access_token}"}

    page = 1
    activities: list[dict] = []

    while True:
        query = urlencode(
            {
                "after": int(start_dt.timestamp()),
                "before": int(end_dt.timestamp()),
                "per_page": per_page,
                "page": page,
            }
        )
        page_data = http_json(f"{ACTIVITIES_URL}?{query}", headers=headers)
        if not isinstance(page_data, list):
            raise RuntimeError("Unexpected Strava activities response format")
        if not page_data:
            break
        activities.extend(page_data)
        page += 1

    if name_prefix:
        activities = [
            activity
            for activity in activities
            if str(activity.get("name", "")).startswith(name_prefix)
        ]

    activities.sort(key=lambda activity: activity.get("start_date_local", ""))
    return activities


def fetch_streams(
    access_token: str,
    *,
    activity_id: int,
    keys: str = DEFAULT_STREAM_KEYS,
) -> dict:
    headers = {"Authorization": f"Bearer {access_token}"}
    query = urlencode({"keys": keys, "key_by_type": "true"})
    url = STREAMS_URL_TEMPLATE.format(activity_id=activity_id)
    data = http_json(f"{url}?{query}", headers=headers)
    if not isinstance(data, dict):
        raise RuntimeError(f"Unexpected stream response format for activity {activity_id}")
    return data


def fetch_gpx(access_token: str, *, activity_id: int) -> bytes:
    headers = {"Authorization": f"Bearer {access_token}"}
    url = GPX_URL_TEMPLATE.format(activity_id=activity_id)
    return http_bytes(url, headers=headers)


def ensure_dir(path: str | Path) -> Path:
    output_dir = Path(path)
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def write_json(path: str | Path, payload: dict | list) -> None:
    Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")


def write_bytes(path: str | Path, payload: bytes) -> None:
    Path(path).write_bytes(payload)


def summarize_activities(activities: list[dict]) -> str:
    if not activities:
        return "0 activities"
    first = activities[0].get("start_date_local", "unknown")
    last = activities[-1].get("start_date_local", "unknown")
    return f"{len(activities)} activities ({first} -> {last})"


def read_activity_ids(args: argparse.Namespace) -> list[int]:
    ids: list[int] = []
    if args.activity_ids:
        ids.extend(args.activity_ids)

    if args.activity_ids_file:
        for raw_line in Path(args.activity_ids_file).read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            ids.append(int(line))

    deduped: list[int] = []
    seen: set[int] = set()
    for activity_id in ids:
        if activity_id not in seen:
            seen.add(activity_id)
            deduped.append(activity_id)
    return deduped


def save_activity_files(activities: list[dict], output_dir: str | Path) -> list[Path]:
    output_root = ensure_dir(output_dir)
    paths: list[Path] = []
    for activity in activities:
        activity_id = activity.get("id")
        if activity_id is None:
            continue
        output_path = output_root / f"activity_{activity_id}.json"
        write_json(output_path, activity)
        paths.append(output_path)
    return paths


def save_stream_files(
    access_token: str,
    activity_ids: Iterable[int],
    *,
    output_dir: str | Path,
    keys: str = DEFAULT_STREAM_KEYS,
) -> list[Path]:
    output_root = ensure_dir(output_dir)
    paths: list[Path] = []
    for activity_id in activity_ids:
        stream_data = fetch_streams(access_token, activity_id=activity_id, keys=keys)
        output_path = output_root / f"activity_{activity_id}.json"
        write_json(output_path, stream_data)
        paths.append(output_path)
    return paths


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Fetch Strava activity JSON and stream data using env-based auth."
    )
    parser.add_argument(
        "--env-file",
        default=str(DEFAULT_ENV_PATH),
        help=f"Path to .env file with Strava credentials (default: {DEFAULT_ENV_PATH})",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    activities_parser = subparsers.add_parser(
        "activities",
        help="Fetch activity JSON for a date range",
    )
    activities_parser.add_argument("--start-date", required=True, help="YYYY-MM-DD or ISO datetime")
    activities_parser.add_argument("--end-date", required=True, help="YYYY-MM-DD or ISO datetime")
    activities_parser.add_argument(
        "--name-prefix",
        help="Optional prefix filter, for example NAE",
    )
    activities_parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_ACTIVITY_DIR),
        help="Directory for JSON output",
    )
    activities_parser.add_argument(
        "--output-name",
        help="Optional filename for combined JSON output",
    )
    activities_parser.add_argument(
        "--save-individual",
        action="store_true",
        help="Also save one JSON file per activity id",
    )

    streams_parser = subparsers.add_parser(
        "streams",
        help="Fetch stream JSON for one or more activity ids",
    )
    streams_parser.add_argument(
        "--activity-ids",
        nargs="*",
        type=int,
        help="One or more Strava activity ids",
    )
    streams_parser.add_argument(
        "--activity-ids-file",
        help="Text file with one activity id per line",
    )
    streams_parser.add_argument(
        "--keys",
        default=DEFAULT_STREAM_KEYS,
        help=f"Comma-separated stream keys (default: {DEFAULT_STREAM_KEYS})",
    )
    streams_parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_STREAM_DIR),
        help="Directory for stream JSON output",
    )

    gpx_parser = subparsers.add_parser(
        "gpx",
        help="Export GPX for one or more activity ids",
    )
    gpx_parser.add_argument(
        "--activity-ids",
        nargs="*",
        type=int,
        help="One or more Strava activity ids",
    )
    gpx_parser.add_argument(
        "--activity-ids-file",
        help="Text file with one activity id per line",
    )
    gpx_parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_GPX_DIR),
        help="Directory for GPX output",
    )

    return parser


def run_activities(args: argparse.Namespace) -> int:
    access_token = refresh_access_token()
    activities = fetch_activities(
        access_token,
        start_date=args.start_date,
        end_date=args.end_date,
        name_prefix=args.name_prefix,
    )

    output_dir = ensure_dir(args.output_dir)
    filename = args.output_name or (
        f"activities_{args.start_date.replace(':', '').replace('-', '')}_"
        f"{args.end_date.replace(':', '').replace('-', '')}.json"
    )
    combined_path = output_dir / filename
    write_json(combined_path, activities)

    if args.save_individual:
        save_activity_files(activities, output_dir)

    print(f"Saved {summarize_activities(activities)} to {combined_path}")
    if args.save_individual:
        print(f"Saved individual activity files in {output_dir}")
    return 0


def run_streams(args: argparse.Namespace) -> int:
    activity_ids = read_activity_ids(args)
    if not activity_ids:
        raise RuntimeError("No activity ids supplied. Use --activity-ids and/or --activity-ids-file.")

    access_token = refresh_access_token()
    output_paths = save_stream_files(
        access_token,
        activity_ids,
        output_dir=args.output_dir,
        keys=args.keys,
    )

    for activity_id, output_path in zip(activity_ids, output_paths):
        print(f"Saved streams for activity {activity_id} to {output_path}")
    return 0


def run_gpx(args: argparse.Namespace) -> int:
    activity_ids = read_activity_ids(args)
    if not activity_ids:
        raise RuntimeError("No activity ids supplied. Use --activity-ids and/or --activity-ids-file.")

    access_token = refresh_access_token()
    output_dir = ensure_dir(args.output_dir)
    for activity_id in activity_ids:
        output_path = output_dir / f"activity_{activity_id}.gpx"
        write_bytes(output_path, fetch_gpx(access_token, activity_id=activity_id))
        print(f"Saved GPX for activity {activity_id} to {output_path}")
    return 0


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    load_dotenv(args.env_file)

    try:
        if args.command == "activities":
            return run_activities(args)
        if args.command == "streams":
            return run_streams(args)
        if args.command == "gpx":
            return run_gpx(args)
        parser.error(f"Unsupported command: {args.command}")
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

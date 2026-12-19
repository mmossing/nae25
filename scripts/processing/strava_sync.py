"""Compatibility wrapper around the env-based Strava client."""

from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.processing import strava_client


class ActivityRecord:
    """Small adapter that preserves the old attribute-based interface."""

    def __init__(self, payload: dict):
        self._payload = payload

    def __getattr__(self, name: str):
        if name == "start_date_local":
            return strava_client.parse_datetime(self._payload.get("start_date_local"))
        if name == "start_date":
            return strava_client.parse_datetime(self._payload.get("start_date"))
        if name in self._payload:
            return self._payload[name]
        raise AttributeError(name)

    def to_dict(self) -> dict:
        return dict(self._payload)


class StravaSync:
    """Handle Strava authentication and data export for the repo workflow."""

    def __init__(self):
        strava_client.load_dotenv()
        self.access_token: str | None = None
        self.raw_data_dir = strava_client.ensure_dir(strava_client.DEFAULT_ACTIVITY_DIR)
        self.stream_data_dir = strava_client.ensure_dir(strava_client.DEFAULT_STREAM_DIR)
        self.gpx_dir = strava_client.ensure_dir(strava_client.DEFAULT_GPX_DIR)
        self.processed_data_dir = Path("data/processed/daily")
        self.processed_data_dir.mkdir(parents=True, exist_ok=True)

    def authenticate(self) -> str:
        self.access_token = strava_client.refresh_access_token()
        return self.access_token

    def _token(self) -> str:
        return self.access_token or self.authenticate()

    def get_activities(self, after=None, before=None, limit=30):
        start_dt = after or (datetime.now(timezone.utc) - timedelta(days=30))
        end_dt = before or datetime.now(timezone.utc)
        activities = strava_client.fetch_activities(
            self._token(),
            start_date=start_dt.isoformat(),
            end_date=end_dt.isoformat(),
        )
        wrapped = [ActivityRecord(activity) for activity in activities]
        return wrapped[:limit] if limit else wrapped

    def get_activity_by_date(self, value):
        if isinstance(value, str):
            selected_date = datetime.fromisoformat(value).date()
        elif isinstance(value, datetime):
            selected_date = value.date()
        elif isinstance(value, date):
            selected_date = value
        else:
            raise TypeError("date must be a YYYY-MM-DD string or a date/datetime object")

        start_dt = datetime.combine(selected_date, datetime.min.time(), tzinfo=timezone.utc)
        end_dt = start_dt + timedelta(days=1)
        activities = self.get_activities(after=start_dt, before=end_dt, limit=0)

        if not activities:
            return None
        if len(activities) == 1:
            return activities[0]

        rides = [activity for activity in activities if getattr(activity, "type", None) == "Ride"]
        candidates = rides or activities
        return max(candidates, key=lambda activity: float(activity.to_dict().get("distance", 0)))

    def save_activity_raw(self, activity):
        output_path = self.raw_data_dir / f"activity_{activity.id}.json"
        strava_client.write_json(output_path, activity.to_dict())
        return output_path

    def download_gpx(self, activity_id, output_dir=None):
        destination_dir = strava_client.ensure_dir(output_dir or self.gpx_dir)
        output_path = destination_dir / f"activity_{activity_id}.gpx"
        gpx_bytes = strava_client.fetch_gpx(self._token(), activity_id=activity_id)
        strava_client.write_bytes(output_path, gpx_bytes)
        return output_path

    def get_activity_streams(self, activity_id):
        return strava_client.fetch_streams(self._token(), activity_id=activity_id)

    def sync_recent_activities(self, days=7):
        after = datetime.now(timezone.utc) - timedelta(days=days)
        activities = self.get_activities(after=after, before=datetime.now(timezone.utc), limit=0)
        synced = []
        for activity in activities:
            if getattr(activity, "type", None) == "Ride":
                self.save_activity_raw(activity)
                synced.append(activity)
        return synced


def main():
    parser = argparse.ArgumentParser(description="Sync Strava activities into repo storage")
    parser.add_argument("--date", help="Specific date to sync (YYYY-MM-DD)")
    parser.add_argument("--days", type=int, default=7, help="Number of recent days to sync")
    parser.add_argument("--gpx", action="store_true", help="Download GPX files")

    args = parser.parse_args()

    sync = StravaSync()

    if args.date:
        activity = sync.get_activity_by_date(args.date)
        if activity:
            activity_path = sync.save_activity_raw(activity)
            print(f"Saved activity data: {activity_path}")
            if args.gpx:
                gpx_path = sync.download_gpx(activity.id)
                print(f"Saved GPX: {gpx_path}")
        else:
            print(f"No activity found for {args.date}")
    else:
        activities = sync.sync_recent_activities(days=args.days)
        print(f"Synced {len(activities)} rides from the last {args.days} day(s)")
        if args.gpx:
            for activity in activities:
                gpx_path = sync.download_gpx(activity.id)
                print(f"Saved GPX: {gpx_path}")


if __name__ == "__main__":
    main()

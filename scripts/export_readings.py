#!/usr/bin/env python3
"""Export bucketed sensor averages from Supabase to static JSON for the Pages site.

Needs SUPABASE_URL and SUPABASE_SERVICE_KEY (secret key or legacy service-role JWT).
Uses the Python standard library only.
"""

import datetime as dt
import json
import os
import pathlib
import urllib.request

# name -> (bucket size in minutes, history in days)
WINDOWS = {"2d": (1, 2), "10d": (10, 10), "30d": (30, 30)}
OUT_DIR = pathlib.Path("site/data")


def export_window(base_url, key, bucket_minutes, since):
    body = json.dumps({"bucket_minutes": bucket_minutes, "since_ts": since.isoformat()}).encode()
    request = urllib.request.Request(
        f"{base_url}/rest/v1/rpc/export_window",
        data=body,
        method="POST",
        headers={
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
    )
    if key.startswith("sb_secret_"):
        request.remove_header("Authorization")
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def main():
    base_url = os.environ["SUPABASE_URL"].rstrip("/")
    key = os.environ["SUPABASE_SERVICE_KEY"]
    now = dt.datetime.now(dt.timezone.utc)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    for name, (bucket_minutes, days) in WINDOWS.items():
        rows = export_window(base_url, key, bucket_minutes, now - dt.timedelta(days=days))
        payload = {
            "generated": now.isoformat(timespec="minutes"),
            "bucket_minutes": bucket_minutes,
            "rows": rows,
        }
        (OUT_DIR / f"{name}.json").write_text(json.dumps(payload, separators=(",", ":")))
        print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()

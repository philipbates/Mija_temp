#!/usr/bin/env python3
"""Export bucketed sensor averages from Supabase to static JSON for the Pages site.

Needs SUPABASE_URL and SUPABASE_SERVICE_KEY (secret key `sb_secret_...` sent in
the apikey header, or legacy service_role JWT sent in apikey and Authorization).
Uses the Python standard library only.
"""

import datetime as dt
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

# name -> (bucket size in minutes, history in days)
WINDOWS = {"2d": (10, 2), "5d": (10, 5), "10d": (10, 10), "30d": (30, 30)}
OUT_DIR = pathlib.Path("site/data")


def export_window(base_url, key, bucket_minutes, since):
    body = json.dumps({"bucket_minutes": bucket_minutes, "since_ts": since.isoformat()}).encode()
    headers = {
        "apikey": key,
        "Content-Type": "application/json",
    }
    # Legacy service_role keys are JWTs and require Authorization: Bearer;
    # new sb_secret_* keys are opaque and fail with 401 if sent as Bearer JWTs.
    if not key.startswith("sb_"):
        headers["Authorization"] = f"Bearer {key}"

    request = urllib.request.Request(
        f"{base_url}/rest/v1/rpc/export_window",
        data=body,
        method="POST",
        headers=headers,
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace").strip()
        raise SystemExit(f"Supabase RPC failed with HTTP {err.code} {err.reason}: {detail}") from err


def main():
    base_url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_KEY", "").strip()
    if not base_url:
        sys.exit("SUPABASE_URL is missing or empty (check GitHub Actions secret SUPABASE_URL).")
    if not key:
        sys.exit("SUPABASE_SERVICE_KEY is missing or empty (check GitHub Actions secret SUPABASE_SECRET_KEY).")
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

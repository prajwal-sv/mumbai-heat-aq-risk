import json
import os
import sys
import time
import requests
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("OPENAQ_API_KEY")
if not api_key:
    raise ValueError("OPENAQ_API_KEY is missing. Add it to your .env file.")

headers = {"X-API-Key": api_key}

folder = sys.argv[1] if len(sys.argv) > 1 else "data/clean"
with open(f"{folder}/stations_config.json", encoding="utf-8") as f:
    config = json.load(f)

end_date = datetime.now(timezone.utc) + timedelta(days=1)
end_date = end_date.strftime("%Y-%m-%dT00:00:00Z")
params = {
    "datetime_from": "2025-02-18T00:00:00Z",
    "datetime_to": end_date,
    "limit": 1000,
}
failed = []

for station_key, station in config.items():
    for variable, sensor_id in station["sensors"].items():
        url = f"https://api.openaq.org/v3/sensors/{sensor_id}/days"
        r = requests.get(url, params=params, headers=headers, timeout=60)

        if r.status_code == 429:
            print("Too many requests, waiting 60 seconds...")
            time.sleep(60)
            r = requests.get(url, params=params, headers=headers, timeout=60)

        if r.status_code != 200:
            print(station_key, variable, "failed, status", r.status_code)
            failed.append((station_key, variable))
            continue

        base = f"data/raw/openaq_days_{station_key}_{variable}"
        with open(base + ".json", "w", encoding="utf-8") as f:
            f.write(r.text)

        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        with open(base + "_metadata.md", "w", encoding="utf-8") as f:
            f.write(f"Source: OpenAQ API v3\nURL: {r.url}\nDownloaded: {now}\nSensor: {sensor_id}\n")

        row_count = len(r.json()["results"])
        print(
            station_key,
            variable,
            "rows:",
            row_count,
            "(WARNING: may be cut off)" if row_count >= 1000 else "",
        )
        time.sleep(1.2)

print("Failed downloads:", failed if failed else "none")
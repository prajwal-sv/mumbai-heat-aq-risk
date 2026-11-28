import json, os, time, requests
from dotenv import load_dotenv

load_dotenv(".env")
headers = {"X-API-Key": os.getenv("OPENAQ_API_KEY")}
NEW_IDS = [6943, 3409471, 3409475, 3409477, 3409487]  # active Navi Mumbai stations

new = {}
for i in NEW_IDS:
    r = requests.get(f"https://api.openaq.org/v3/locations/{i}", headers=headers, timeout=30)
    r.raise_for_status()
    s = r.json()["results"][0]
    sensors = {}
    for x in s["sensors"]:
        p = x["parameter"]["name"]
        if p in ("pm25", "pm10", "temperature"):
            sensors[p] = max(sensors.get(p, 0), x["id"])  # newest sensor
    new[f"loc{i}"] = {"location_id": i, "name": s["name"], "operator": s["name"].split(" - ")[-1],
                      "lat": s["coordinates"]["latitude"], "lon": s["coordinates"]["longitude"],
                      "sensors": sensors}
    time.sleep(1.2)

with open("data/clean/stations_config.json", encoding="utf-8") as f:
    old = json.load(f)

os.makedirs("data/experiment/new", exist_ok=True)
for path, config in [("data/experiment/new", new), ("data/experiment", {**old, **new})]:
    with open(f"{path}/stations_config.json", "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    print(path, "stations:", len(config))

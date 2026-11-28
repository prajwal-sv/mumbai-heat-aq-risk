import json
from datetime import datetime, timedelta, timezone

KEEP_WORDS = ["Mumbai"]
DROP_WORDS = []
MAX_AGE_DAYS = 7

with open("data/raw/openaq_locations_mumbai.json", encoding="utf-8") as f:
    all_stations = json.load(f)["results"]

now = datetime.now(timezone.utc)
station_config = {}

for station in all_stations:
    name = station["name"]

    # Keep names that contain one of our chosen words.
    keep_station = False
    for word in KEEP_WORDS:
        if word in name:
            keep_station = True
            break
    if not keep_station:
        continue

    # Skip names that contain a word we chose to exclude.
    drop_station = False
    for word in DROP_WORDS:
        if word in name:
            drop_station = True
            break
    if drop_station:
        continue

    if not station["datetimeLast"]:
        continue

    last_reading = datetime.fromisoformat(
        station["datetimeLast"]["utc"].replace("Z", "+00:00")
    )
    age = now - last_reading
    if age > timedelta(days=MAX_AGE_DAYS):
        continue

    # Save the newest sensor ID for each variable.
    sensors = {}
    for sensor in station["sensors"]:
        variable = sensor["parameter"]["name"]
        sensor_id = sensor["id"]

        if variable not in ("pm25", "pm10", "temperature"):
            continue

        if variable not in sensors or sensor_id > sensors[variable]:
            sensors[variable] = sensor_id

    if "pm25" not in sensors or "pm10" not in sensors:
        continue

    location_id = station["id"]
    if " - " in name:
        operator = name.split(" - ")[-1]
    else:
        operator = "unknown"

    station_config[f"loc{location_id}"] = {
        "location_id": location_id,
        "name": name,
        "operator": operator,
        "lat": station["coordinates"]["latitude"],
        "lon": station["coordinates"]["longitude"],
        "sensors": sensors,
    }

with open("data/clean/stations_config.json", "w", encoding="utf-8") as f:
    json.dump(station_config, f, indent=2)

print("Stations kept:", len(station_config))
for station in sorted(station_config.values(), key=lambda item: item["name"]):
    print(
        f"  {station['name']:55} "
        f"sensors: {sorted(station['sensors'])}"
    )

without_temperature = 0
for station in station_config.values():
    if "temperature" not in station["sensors"]:
        without_temperature += 1
print("Without a temperature sensor:", without_temperature)

# Stations less than 300 metres apart may be at the same place.
stations = list(station_config.values())
for first_index in range(len(stations)):
    for second_index in range(first_index + 1, len(stations)):
        first_station = stations[first_index]
        second_station = stations[second_index]

        latitude_distance = (
            (first_station["lat"] - second_station["lat"]) * 111
        )
        longitude_distance = (
            (first_station["lon"] - second_station["lon"]) * 105
        )
        distance_km = (
            latitude_distance ** 2 + longitude_distance ** 2
        ) ** 0.5

        if distance_km < 0.3:
            distance_metres = distance_km * 1000
            print(
                f"Close together ({distance_metres:.0f} m): "
                f"{first_station['name']} | {second_station['name']}"
            )
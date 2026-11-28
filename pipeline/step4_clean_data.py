import json
import os
import sys
import pandas as pd

# These are project choices. They are not official limits.
folder = sys.argv[1] if len(sys.argv) > 1 else "data/clean"

with open(f"{folder}/stations_config.json", encoding="utf-8") as f:
    station_config = json.load(f)

stations = list(station_config.keys())
VARIABLES = ["pm25", "pm10", "temperature"]
MIN_COVERAGE = 75
PM_MAX = 1000
PM_JUMP = 5
PM_JUMP_MIN = 200
TEMP_MIN = 10
TEMP_MAX = 45
TEMP_JUMP = 8

# Read the raw files. This script does not change those files.
rows = []
for station in stations:
    for variable in VARIABLES:
        path = f"data/raw/openaq_days_{station}_{variable}.json"
        if not os.path.exists(path):
            # Some stations do not have a temperature sensor.
            continue

        with open(path, encoding="utf-8") as f:
            results = json.load(f)["results"]

        for r in results:
            rows.append({
                "station": station,
                "variable": variable,
                "date_ist": r["period"]["datetimeFrom"]["local"][:10],
                "start_utc": r["period"]["datetimeFrom"]["utc"],
                "value": r["value"],
                "coverage_pct": (r.get("coverage") or {}).get("percentCoverage"),
            })

df = pd.DataFrame(rows)
df["date_ist"] = pd.to_datetime(df["date_ist"])
df["usable"] = df["coverage_pct"] >= MIN_COVERAGE
df["suspect"] = False
df["reason"] = ""

# Find PM rows and temperature rows.
is_pm = df["variable"].isin(["pm25", "pm10"])
is_temperature = df["variable"] == "temperature"

# Flag PM values that cannot be correct.
impossible_pm = is_pm & ((df["value"] <= 0) | (df["value"] > PM_MAX))
df.loc[impossible_pm, ["suspect", "reason"]] = [True, "impossible value"]

# Compare each PM value with the median for that variable and date.
day_median = df.groupby(["variable", "date_ist"])["value"].transform("median")
very_high_pm = (
    is_pm
    & ~impossible_pm
    & (df["value"] > PM_JUMP * day_median)
    & (df["value"] > PM_JUMP_MIN)
)
df.loc[very_high_pm, ["suspect", "reason"]] = [
    True,
    "far above other stations",
]

# Flag temperatures outside the expected range.
impossible_temperature = is_temperature & (
    (df["value"] < TEMP_MIN) | (df["value"] > TEMP_MAX)
)
df.loc[impossible_temperature, ["suspect", "reason"]] = [
    True,
    "impossible temperature",
]

# Compare other temperatures with the median for that date.
valid_temperatures = df["value"].where(
    is_temperature & ~impossible_temperature
)
temperature_median = valid_temperatures.groupby(
    [df["variable"], df["date_ist"]]
).transform("median")
unusual_temperature = (
    is_temperature
    & ~impossible_temperature
    & ((df["value"] - temperature_median).abs() > TEMP_JUMP)
)
df.loc[unusual_temperature, ["suspect", "reason"]] = [
    True,
    "far from other stations",
]

# Keep good-coverage values that were not flagged.
df["keep"] = df["usable"] & ~df["suspect"]
df["clean_value"] = df["value"].where(df["keep"])

df.to_csv(f"{folder}/daily_clean_final.csv", index=False)
df[df["suspect"]].to_csv(f"{folder}/flagged_days_final.csv", index=False)

print("Stations read:", df["station"].nunique())
print("Flagged PM rows:", int((df["suspect"] & is_pm).sum()))
print(
    "Flagged temperature rows:",
    int((df["suspect"] & is_temperature).sum()),
)
print("\nDays with a clean value:")
print(df[df["keep"]].groupby(["station", "variable"]).size().unstack())
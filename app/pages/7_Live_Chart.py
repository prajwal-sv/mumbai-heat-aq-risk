import json
import os
import requests
import pandas as pd
import plotly.express as px
import streamlit as st
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from streamlit.errors import StreamlitSecretNotFoundError

load_dotenv()
try:
    KEY = st.secrets["OPENAQ_API_KEY"]
except (KeyError, StreamlitSecretNotFoundError):
    KEY = os.getenv("OPENAQ_API_KEY")

with open("data/clean/stations_config.json", encoding="utf-8") as f:
    CONFIG = json.load(f)

STATIONS = {}
for station in CONFIG.values():
    STATIONS[station["name"]] = (
        station["operator"],
        station["sensors"],
    )

LABELS = {"pm25": "PM2.5", "pm10": "PM10", "temperature": "Temperature"}
UNITS = {"pm25": "µg/m³", "pm10": "µg/m³", "temperature": "°C"}


@st.cache_data(ttl=300)
def get_readings(sensor_id):
    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(hours=48)
    time_format = "%Y-%m-%dT%H:%M:%SZ"

    url = f"https://api.openaq.org/v3/sensors/{sensor_id}/measurements"
    params = {
        "datetime_from": start_time.strftime(time_format),
        "datetime_to": end_time.strftime(time_format),
        "limit": 1000,
    }

    response = requests.get(
        url,
        params=params,
        headers={"X-API-Key": KEY},
        timeout=30,
    )
    response.raise_for_status()

    readings = []
    for result in response.json()["results"]:
        reading_time = result["period"]["datetimeFrom"]["utc"]
        value = result["value"]
        readings.append((reading_time, value))

    return readings


def is_valid(variable, value):
    if variable == "temperature":
        return 10 <= value <= 45

    return 0 < value <= 1000


st.title("Last 48 hours")
name = st.selectbox("Station", sorted(STATIONS))
variable = st.selectbox("Variable", list(LABELS), format_func=lambda v: LABELS[v])
operator, sensors = STATIONS[name]

if not KEY:
    st.error("Add OPENAQ_API_KEY to your .env file or Streamlit secrets.")
    st.stop()

if variable not in sensors:
    st.warning("This station has no sensor for this variable.")
    st.stop()

try:
    rows = get_readings(sensors[variable])
except requests.RequestException:
    st.error("OpenAQ did not answer, possibly because of its rate limit. Try again in a minute.")
    st.stop()

if not rows:
    st.warning("No readings in the last 48 hours for this station and variable.")
    st.stop()

valid_times = []
valid_values = []
bad_reading_count = 0

for reading_time, value in rows:
    if is_valid(variable, value):
        valid_times.append(reading_time)
        valid_values.append(value)
    else:
        bad_reading_count += 1

if not valid_values:
    st.warning("No valid readings in the last 48 hours for this station and variable.")
    st.stop()

reading_times = pd.to_datetime(valid_times, utc=True)
reading_times = reading_times.tz_convert("Asia/Kolkata")
readings = pd.Series(valid_values, index=reading_times).sort_index()

all_times = pd.date_range(
    readings.index.min(),
    readings.index.max(),
    freq="15min",
)
readings = readings.reindex(all_times)

fig = px.line(
    x=readings.index,
    y=readings.values,
    labels={"x": "Time (IST)", "y": UNITS[variable]},
)
fig.update_layout(
    title=f"{LABELS[variable]} at {name} (15-minute readings)"
)
st.plotly_chart(fig, use_container_width=True)

latest_time = readings.dropna().index.max()
age_hours = (
    datetime.now(timezone.utc) - latest_time.tz_convert("UTC")
).total_seconds() / 3600

if age_hours < 2:
    freshness_label = "Live"
elif age_hours < 48:
    freshness_label = "Delayed"
else:
    freshness_label = "Historical"

st.caption(
    f"{freshness_label} | newest point: "
    f"{latest_time:%d %b %Y, %H:%M IST} | "
    f"Source: OpenAQ, station operator {operator}"
)
st.caption(
    f"Each point is a 15-minute period, shown at its start. "
    f"{bad_reading_count} reading(s) failed our checks and were left out. "
    "Gaps are not filled."
)
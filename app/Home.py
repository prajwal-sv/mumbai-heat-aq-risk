import json
import os
import requests
import streamlit as st
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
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
    sensor_names = {}
    for variable, sensor_id in station["sensors"].items():
        sensor_names[sensor_id] = variable

    STATIONS[station["name"]] = (
        station["location_id"],
        station["operator"],
        sensor_names,
    )

LABELS = {"pm25": "PM2.5", "pm10": "PM10", "temperature": "Temperature"}
UNITS = {"pm25": "µg/m³", "pm10": "µg/m³", "temperature": "°C"}


@st.cache_data(ttl=300)
def get_latest(location_id):
    url = f"https://api.openaq.org/v3/locations/{location_id}/latest"
    response = requests.get(
        url,
        headers={"X-API-Key": KEY},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["results"]


def is_valid(variable, value):
    if variable == "temperature":
        return 10 <= value <= 45

    return 0 < value <= 1000


def freshness(age_hours):
    if age_hours < 2:
        return "Live"
    if age_hours < 48:
        return "Delayed"

    return "Historical"


st.title("Mumbai air quality and temperature")
name = st.selectbox("Station", sorted(STATIONS))
location_id, operator, sensors = STATIONS[name]

if not KEY:
    st.error("Add OPENAQ_API_KEY to your .env file or Streamlit secrets.")
    st.stop()

try:
    results = get_latest(location_id)
except requests.RequestException:
    st.error("OpenAQ did not answer, possibly because of its rate limit. Try again in a minute.")
    st.stop()

now = datetime.now(timezone.utc)
columns = st.columns(3)
variables = ["pm25", "pm10", "temperature"]

for index, variable in enumerate(variables):
    item = None
    for result in results:
        if sensors.get(result["sensorsId"]) == variable:
            item = result
            break

    with columns[index]:
        st.subheader(LABELS[variable])
        if item is None:
            st.write("No data")
            continue

        when = datetime.fromisoformat(item["datetime"]["utc"].replace("Z", "+00:00"))
        age = (now - when).total_seconds() / 3600
        when_ist = when.astimezone(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y, %H:%M IST")

        if is_valid(variable, item["value"]):
            st.metric("Latest reading", f"{item['value']:.1f} {UNITS[variable]}")
        else:
            st.metric("Latest reading", "No valid reading")

        st.caption(f"{freshness(age)} | reading time: {when_ist}")
        st.caption(f"Source: OpenAQ, station operator {operator}")
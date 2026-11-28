import os
import requests
from dotenv import load_dotenv

# Read the API key from the .env file.
load_dotenv()
api_key = os.getenv("OPENAQ_API_KEY")

if not api_key:
    raise ValueError("OPENAQ_API_KEY is missing. Add it to your .env file.")

url = "https://api.openaq.org/v3/locations"
params = {
    "coordinates": "19.0760,72.8777",
    "radius": 25000,
    "limit": 1000,
}
headers = {"X-API-Key": api_key}

response = requests.get(url, params=params, headers=headers, timeout=30)
response.raise_for_status()
print("Status:", response.status_code)

os.makedirs("data/raw", exist_ok=True)
with open("data/raw/openaq_locations_mumbai.json", "w", encoding="utf-8") as file:
    file.write(response.text)

# Print one line for each station.
stations = response.json()["results"]
print("Stations found:", len(stations))

for station in stations:
    first_reading = station["datetimeFirst"]
    last_reading = station["datetimeLast"]

    if first_reading:
        first_date = first_reading["utc"]
    else:
        first_date = "none"

    if last_reading:
        last_date = last_reading["utc"]
    else:
        last_date = "none"

    print(station["id"], "|", station["name"], "|", first_date, "|", last_date)


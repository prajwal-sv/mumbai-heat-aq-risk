import json
import pandas as pd
import plotly.express as px
import streamlit as st

@st.cache_data
def load():
    return pd.read_csv("data/clean/daily_clean_final.csv", parse_dates=["date_ist"])

df = load()
with open("data/clean/stations_config.json", encoding="utf-8") as f:
    station_config = json.load(f)

station_names = {}
for station_id, station in station_config.items():
    station_names[station_id] = station["name"]
df["station"] = df["station"].map(station_names)
st.title("Data quality")

df["low_coverage"] = ~df["usable"]
summary = df.groupby(["station", "variable"]).agg(
    first=("date_ist", "min"),
    last=("date_ist", "max"),
    rows=("date_ist", "count"),
    low_coverage=("low_coverage", "sum"),
    flagged=("suspect", "sum"),
    clean=("clean_value", "count"),
).reset_index()
summary["calendar_days"] = (
    summary["last"] - summary["first"]
).dt.days + 1
summary["no_row"] = summary["calendar_days"] - summary["rows"]
summary["clean_pct"] = (
    100 * summary["clean"] / summary["calendar_days"]
).round(0)

fig = px.bar(
    summary,
    x="station",
    y="clean_pct",
    color="variable",
    barmode="group",
    labels={
        "clean_pct": "Days with a clean value (%)",
        "station": "Station",
    },
)
fig.update_layout(title="Share of calendar days with a clean value")
st.plotly_chart(fig, use_container_width=True)

st.subheader("Summary by station and variable")
summary_names = {
    "first": "First day",
    "last": "Last day",
    "rows": "Days with a row",
    "low_coverage": "Low coverage (under 75%)",
    "flagged": "Flagged as suspect",
    "clean": "Clean days",
    "calendar_days": "Calendar days",
    "no_row": "Days with no row",
    "clean_pct": "Clean %",
}
summary = summary.rename(columns=summary_names)
st.dataframe(summary, hide_index=True, use_container_width=True)
st.caption("A day can be both low coverage and flagged, so those two columns can overlap. "
           "Days with no row were never returned by OpenAQ.")

st.subheader("Every flagged day")
flagged = df[df["suspect"]].sort_values(["station", "variable", "date_ist"])
flagged_rows = flagged[
    ["station", "variable", "date_ist", "value", "reason"]
].copy()
flagged_rows["date_ist"] = flagged_rows["date_ist"].dt.strftime("%d %b %Y")
st.dataframe(flagged_rows, hide_index=True, use_container_width=True)

st.caption("Historical | daily data, IST days | Source: OpenAQ daily summaries after our cleaning | "
           "Flagged days are blanked, never filled. The limits are our own choices.")
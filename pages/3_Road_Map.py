import html

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from database import load_all_detections


st.set_page_config(
    page_title="Road Map - MARG KAVACH",
    page_icon="🗺️",
    layout="wide",
)

st.title("Interactive Geotagged Road Hazard Map")

df = load_all_detections()
if df.empty:
    st.warning(
        "No defect records found in the database. "
        "Run an inspection to populate the map."
    )
else:
    valid_df = df.dropna(subset=["latitude", "longitude"]).copy()
    valid_df["latitude"] = pd.to_numeric(
        valid_df["latitude"],
        errors="coerce",
    )
    valid_df["longitude"] = pd.to_numeric(
        valid_df["longitude"],
        errors="coerce",
    )
    valid_df = valid_df.dropna(subset=["latitude", "longitude"])

    if valid_df.empty:
        st.info("No GPS coordinates available in defect records.")
    else:
        average_latitude = valid_df["latitude"].mean()
        average_longitude = valid_df["longitude"].mean()
        road_map = folium.Map(
            location=[average_latitude, average_longitude],
            zoom_start=12,
        )
        colors = {
            "P0 - Urgent Safety Hazard": "red",
            "P1 - High Priority": "orange",
            "P2 - Medium Priority": "blue",
            "P3 - Low / Monitor": "green",
        }

        for _, row in valid_df.iterrows():
            priority = str(row["priority"])
            road_name = html.escape(str(row["road_name"] or ""))
            road_category = html.escape(str(row["road_category"] or ""))
            status = html.escape(str(row["status"] or ""))
            popup_html = (
                f"<b>Defect ID:</b> #{int(row['id'])}<br>"
                f"<b>Priority:</b> {html.escape(priority)}<br>"
                f"<b>Road:</b> {road_name} ({road_category})<br>"
                f"<b>Potholes:</b> {int(row['pothole_count'])}<br>"
                f"<b>Status:</b> {status}"
            )
            folium.Marker(
                location=[row["latitude"], row["longitude"]],
                popup=folium.Popup(popup_html, max_width=300),
                icon=folium.Icon(
                    color=colors.get(priority, "gray"),
                    icon="exclamation-sign",
                ),
            ).add_to(road_map)

        st_folium(road_map, width=1200, height=550)
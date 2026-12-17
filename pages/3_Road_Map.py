import folium
import pandas as pd
import streamlit as st
from geopy.geocoders import Nominatim
from streamlit_folium import st_folium

from database import load_all_detections


st.set_page_config(
    page_title="MARG KAVACH - GIS Road Map",
    layout="wide",
)

st.title("🗺️ Interactive GIS Defect Map")
st.markdown(
    "Geotagged pothole inspection map aligned with "
    "IRC:82-2023 priority categories."
)

df = load_all_detections()

# 1. Location & Highway Search with Auto-Geocoding
st.subheader("🔍 Search Location / Highway")
search_query = st.text_input(
    "Enter Highway or City "
    "(e.g., 'NH-44 Punjab', 'NH-48 Mumbai', 'Bangalore', 'Jaipur'):",
    placeholder="e.g. NH-44, Karnal, Haryana",
)

search_lat, search_lon = None, None
if search_query:
    try:
        geolocator = Nominatim(user_agent="marg_kavach_pothole_app")
        location = geolocator.geocode(f"{search_query}, India")
        if location:
            search_lat = location.latitude
            search_lon = location.longitude
            st.success(
                f"📍 Found location: **{location.address}** "
                f"({search_lat:.4f}, {search_lon:.4f})"
            )
        else:
            st.warning(
                f"Could not automatically locate '{search_query}'. "
                "Showing the default map view."
            )
    except Exception:
        st.info("Geocoding service unavailable or rate limited.")

# 2. Determine Map Center Dynamically
map_center = [20.5937, 78.9629]
zoom_start = 5

if search_lat is not None and search_lon is not None:
    map_center = [search_lat, search_lon]
    zoom_start = 12
elif not df.empty and {"latitude", "longitude"}.issubset(df.columns):
    valid_coords = df.dropna(subset=["latitude", "longitude"]).copy()
    valid_coords["latitude"] = pd.to_numeric(
        valid_coords["latitude"], errors="coerce"
    )
    valid_coords["longitude"] = pd.to_numeric(
        valid_coords["longitude"], errors="coerce"
    )
    valid_coords = valid_coords.dropna(subset=["latitude", "longitude"])

    if not valid_coords.empty:
        map_center = [
            valid_coords["latitude"].mean(),
            valid_coords["longitude"].mean(),
        ]
        zoom_start = 10

m = folium.Map(
    location=map_center,
    zoom_start=zoom_start,
    tiles="OpenStreetMap",
)

# 3. Add Severity-Coded Markers to Map
def get_marker_color(priority):
    priority_str = str(priority).upper()
    if "P0" in priority_str:
        return "red"
    if "P1" in priority_str:
        return "orange"
    if "P2" in priority_str:
        return "yellow"
    return "green"


if not df.empty:
    for _, row in df.iterrows():
        lat = pd.to_numeric(row.get("latitude"), errors="coerce")
        lon = pd.to_numeric(row.get("longitude"), errors="coerce")

        if pd.isna(lat) or pd.isna(lon) or lat == 0 or lon == 0:
            continue

        color = get_marker_color(row.get("priority", "P3"))
        popup_html = f"""
        <div>
          <h4><b>Defect #{row.get("id", "N/A")}</b></h4>
          <b>Road:</b> {row.get("road_name", "Unknown")}<br>
          <b>Category:</b> {row.get("road_category", "N/A")}<br>
          <b>Potholes Count:</b> {row.get("pothole_count", 1)}<br>
          <b>Priority:</b> <span>{row.get("priority", "N/A")}</span><br>
          <b>Status:</b> {row.get("status", "Pending")}<br>
          <small>{row.get("timestamp", "")}</small>
        </div>
        """
        folium.Marker(
            location=[lat, lon],
            popup=folium.Popup(popup_html, max_width=250),
            tooltip=(
                f"{row.get('road_name', 'Road Defect')} - "
                f"{row.get('priority', '')}"
            ),
            icon=folium.Icon(
                color=color,
                icon="exclamation-triangle",
                prefix="fa",
            ),
        ).add_to(m)

# 4. Render Map in Streamlit
st_folium(m, width=1200, height=600)

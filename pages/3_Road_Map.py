
import streamlit as st
import folium
from streamlit_folium import st_folium
import pandas as pd
from geopy.geocoders import Nominatim

from database import load_all_detections, get_device_id


# ---------------------------------------------------------
# 1. PAGE CONFIGURATION
# ---------------------------------------------------------

st.set_page_config(
    page_title="MARG KAVACH - GIS Road Map",
    page_icon="🗺️",
    layout="wide"
)

st.title("🗺️ Interactive GIS Defect Map")

st.markdown(
    """
    Geotagged pothole inspection map aligned with
    **IRC:82-2023 priority categories**.
    """
)


# ---------------------------------------------------------
# 2. DEVICE VISIBILITY SETTINGS
# ---------------------------------------------------------

show_all = st.session_state.get(
    "show_all_data",
    False
)

df = load_all_detections(
    filter_by_device=not show_all
)

active_unit = st.session_state.get(
    "device_id",
    get_device_id()
)

st.caption(
    f"Displaying: **{'🌐 All Global Units Data' if show_all else f'🔒 Unit: {active_unit}'}**"
)


# ---------------------------------------------------------
# 3. SEARCH LOCATION & DYNAMIC GEOCODING
# ---------------------------------------------------------

st.subheader("🔍 Search Location / State / Highway")

search_query = st.text_input(
    "Enter City, Highway, or State:",
    placeholder="e.g., NH-48 Mumbai, Bangalore, NH-44 Punjab, Jaipur"
)

search_lat = None
search_lon = None
formatted_address = ""


if search_query:

    try:
        geolocator = Nominatim(
            user_agent="marg_kavach_gis_app"
        )

        location = geolocator.geocode(
            f"{search_query}, India",
            timeout=10
        )

        if location:

            search_lat = location.latitude
            search_lon = location.longitude
            formatted_address = location.address

            st.success(
                f"""
                📍 **Target Location:** {formatted_address}

                Coordinates: `{search_lat:.4f}, {search_lon:.4f}`
                """
            )

        else:

            st.warning(
                f"Could not find coordinates for '{search_query}'. "
                "Showing default map view."
            )

    except Exception:

        st.error(
            "Geocoding service is currently unavailable. "
            "Please try again later."
        )


# ---------------------------------------------------------
# 4. DETERMINE MAP CENTER & ZOOM LEVEL
# ---------------------------------------------------------

if search_lat is not None and search_lon is not None:

    map_center = [search_lat, search_lon]
    zoom_start = 12

elif (
    not df.empty
    and "latitude" in df.columns
    and "longitude" in df.columns
):

    valid_coords = df.dropna(
        subset=["latitude", "longitude"]
    )

    valid_coords = valid_coords[
        (valid_coords["latitude"] != 0)
        & (valid_coords["longitude"] != 0)
    ]

    if not valid_coords.empty:

        map_center = [
            valid_coords["latitude"].iloc[0],
            valid_coords["longitude"].iloc[0]
        ]

        zoom_start = 11

    else:

        map_center = [20.5937, 78.9629]
        zoom_start = 5

else:

    # Default map center: India
    map_center = [20.5937, 78.9629]
    zoom_start = 5


# ---------------------------------------------------------
# 5. CREATE FOLIUM MAP
# ---------------------------------------------------------

m = folium.Map(
    location=map_center,
    zoom_start=zoom_start,
    tiles="OpenStreetMap"
)


# ---------------------------------------------------------
# 6. ADD SEARCHED LOCATION MARKER
# ---------------------------------------------------------

if search_lat is not None and search_lon is not None:

    folium.Marker(
        location=[search_lat, search_lon],

        popup=folium.Popup(
            f"<b>Searched Location:</b><br>{formatted_address}",
            max_width=300
        ),

        tooltip=f"Searched: {search_query}",

        icon=folium.Icon(
            color="blue",
            icon="info-sign"
        )

    ).add_to(m)


# ---------------------------------------------------------
# 7. PRIORITY-BASED MARKER COLORS
# ---------------------------------------------------------

def get_marker_color(priority):

    priority_str = str(priority).upper()

    if "P0" in priority_str:
        return "red"

    elif "P1" in priority_str:
        return "orange"

    elif "P2" in priority_str:
        return "beige"

    else:
        return "green"


# ---------------------------------------------------------
# 8. ADD DEFECT MARKERS FROM DATABASE
# ---------------------------------------------------------

if not df.empty:

    for _, row in df.iterrows():

        lat = row.get("latitude")
        lon = row.get("longitude")

        # Skip missing or invalid coordinates
        if pd.isna(lat) or pd.isna(lon):
            continue

        if lat == 0 or lon == 0:
            continue

        # Validate geographic coordinates
        if not (-90 <= lat <= 90):
            continue

        if not (-180 <= lon <= 180):
            continue

        # Marker priority color
        color = get_marker_color(
            row.get("priority", "P3")
        )

        dev_tag = row.get(
            "device_id",
            "Unknown"
        )

        # Defect information
        popup_html = f"""
        <div style="width:230px; font-family:Arial;">

            <h4 style="color:#d9534f;">
                Defect #{row.get('id', 'N/A')}
            </h4>

            <hr>

            <b>Unit ID:</b> {dev_tag}<br>

            <b>Road:</b> {row.get('road_name', 'Unknown')}<br>

            <b>Category:</b> {row.get('road_category', 'N/A')}<br>

            <b>Potholes:</b> {row.get('pothole_count', 1)}<br>

            <b>Priority:</b> {row.get('priority', 'N/A')}<br>

            <b>Status:</b> {row.get('status', 'Pending')}<br>

        </div>
        """

        # Add marker to map
        folium.Marker(

            location=[lat, lon],

            popup=folium.Popup(
                popup_html,
                max_width=300
            ),

            tooltip=(
                f"[{dev_tag}] "
                f"{row.get('road_name', 'Road Defect')} - "
                f"{row.get('priority', '')}"
            ),

            icon=folium.Icon(
                color=color,
                icon="exclamation-triangle",
                prefix="fa"
            )

        ).add_to(m)


# ---------------------------------------------------------
# 9. DISPLAY INTERACTIVE GIS MAP
# ---------------------------------------------------------

st.subheader("📍 Road Defect Locations")

st_folium(
    m,
    width=None,
    height=600,
    use_container_width=True
)


# ---------------------------------------------------------
# 10. MAP LEGEND
# ---------------------------------------------------------

st.markdown("---")

st.subheader("🚦 Defect Priority Legend")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("🔴 **P0 - Urgent**")

with col2:
    st.markdown("🟠 **P1 - High**")

with col3:
    st.markdown("🟡 **P2 - Medium**")

with col4:
    st.markdown("🟢 **P3 - Low**")

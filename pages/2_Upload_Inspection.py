
import streamlit as st
import re
from datetime import datetime

from geopy.geocoders import Nominatim

from database import save_detection, get_device_id


# ---------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------

st.set_page_config(
    page_title="MARG KAVACH - Image Upload & Detection",
    page_icon="📷",
    layout="wide"
)


# ---------------------------------------------------------
# Page Header
# ---------------------------------------------------------

st.title("📷 Road Inspection Image Upload")

st.markdown(
    """
    Upload road defect images for inspection, location
    tagging and maintenance record management.
    """
)


# ---------------------------------------------------------
# Image Upload
# ---------------------------------------------------------

uploaded_file = st.file_uploader(
    "Choose a road image...",
    type=["jpg", "jpeg", "png"]
)

if uploaded_file is not None:

    st.image(
        uploaded_file,
        caption="Uploaded Road Inspection Image",
        use_container_width=True
    )


# ---------------------------------------------------------
# Location Geocoding Function
# ---------------------------------------------------------

def geocode_location(query):
    """
    Attempts to find geographical coordinates using
    OpenStreetMap Nominatim.

    Uses progressive search candidates for road names
    and highway locations.

    Returns:
        latitude, longitude, address
    """

    if not query or not query.strip():
        return None, None, ""

    geolocator = Nominatim(
        user_agent="marg_kavach_upload_v2",
        timeout=10
    )

    # Remove segment and kilometre references
    cleaned_query = re.sub(
        r"(?i)\b(segment|seg|km|part|section)[-\s]*\d+",
        "",
        query
    ).strip()

    # Progressive fallback candidates
    candidates = [
        query.strip(),
        cleaned_query,
        cleaned_query.split()[0]
        if cleaned_query.split()
        else ""
    ]

    # Remove duplicate and empty candidates
    candidates = list(dict.fromkeys(
        candidate for candidate in candidates
        if candidate
    ))

    for candidate in candidates:

        try:

            location = geolocator.geocode(
                candidate + ", India"
            )

            if location is None:
                location = geolocator.geocode(candidate)

            if location:

                return (
                    location.latitude,
                    location.longitude,
                    location.address
                )

        except Exception:
            continue

    return None, None, ""


# ---------------------------------------------------------
# Defect Location & Metadata Form
# ---------------------------------------------------------

with st.form("detection_form"):

    st.subheader("📍 Defect Location & Metadata")

    # Road Location
    location_input = st.text_input(
        "City / Highway / Road Name:",
        value="NH-48 Mumbai Segment-1"
    )

    # Road Category
    road_cat = st.selectbox(
        "Road Category:",
        [
            "National Highway (NH)",
            "State Highway (SH)",
            "Urban Express Corridor",
            "Arterial City Road",
            "Rural Road",
            "Other Road"
        ]
    )

    # Pothole Count
    pothole_count = st.number_input(
        "Pothole Count:",
        min_value=1,
        max_value=20,
        value=2,
        step=1
    )

    # Detection Confidence
    confidence = st.slider(
        "Detection Confidence:",
        min_value=0.5,
        max_value=1.0,
        value=0.92,
        step=0.01
    )

    # Severity Priority
    priority = st.selectbox(
        "Severity Priority:",
        [
            "P0 - Urgent Safety Hazard",
            "P1 - High Priority",
            "P2 - Medium Priority",
            "P3 - Low / Monitor"
        ]
    )

    # Severity Justification
    priority_reason = st.text_area(
        "Severity Justification / Notes:",
        value=(
            "Multiple deep potholes on "
            "high-speed lane corridor."
        )
    )

    # -----------------------------------------------------
    # Manual GPS Coordinates
    # -----------------------------------------------------

    st.markdown("---")

    st.markdown(
        "**Manual Coordinates (Optional Override):**"
    )

    col_lat, col_lon = st.columns(2)

    with col_lat:

        manual_lat = st.number_input(
            "Latitude:",
            value=0.0,
            min_value=-90.0,
            max_value=90.0,
            format="%.6f"
        )

    with col_lon:

        manual_lon = st.number_input(
            "Longitude:",
            value=0.0,
            min_value=-180.0,
            max_value=180.0,
            format="%.6f"
        )

    # Submit Button
    submitted = st.form_submit_button(
        "Save Defect Record"
    )


# ---------------------------------------------------------
# Process Submitted Inspection Record
# ---------------------------------------------------------

if submitted:

    if uploaded_file is None:

        st.error(
            "Please upload a road inspection image first."
        )

    elif not location_input.strip():

        st.error(
            "Please enter a valid road name or location."
        )

    else:

        # -------------------------------------------------
        # 1. Resolve GPS Coordinates
        # -------------------------------------------------

        latitude = None
        longitude = None
        geo_address = ""

        # Check manual coordinate input
        manual_coordinates_entered = (
            manual_lat != 0.0 or manual_lon != 0.0
        )

        if manual_coordinates_entered:

            if manual_lat == 0.0 or manual_lon == 0.0:

                st.error(
                    "Please enter both latitude and longitude "
                    "for manual GPS coordinates."
                )

                st.stop()

            else:

                latitude = manual_lat
                longitude = manual_lon

        else:

            # Automatic geocoding
            with st.spinner(
                "Finding geographical coordinates..."
            ):

                latitude, longitude, geo_address = (
                    geocode_location(location_input)
                )

        # -------------------------------------------------
        # 2. Handle Geocoding Failure
        # -------------------------------------------------

        if latitude is None or longitude is None:

            st.warning(
                f"Could not find exact coordinates for "
                f"'{location_input}'. The record will be "
                "saved without GPS coordinates. Please add "
                "manual coordinates for GIS mapping."
            )

        else:

            st.success(
                f"Location identified: {geo_address}"
            )

        # -------------------------------------------------
        # 3. Prepare Detection Data
        # -------------------------------------------------

        data = {

            "device_id": get_device_id(),

            "timestamp": datetime.now().astimezone().strftime(
                "%Y-%m-%d %H:%M:%S %z"
            ),

            "source_type": "Uploaded Image",

            "image_name": uploaded_file.name,

            "road_category": road_cat,

            "road_name": location_input.strip(),

            "pothole_count": int(pothole_count),

            "confidence": float(confidence),

            "latitude": latitude,

            "longitude": longitude,

            "priority": priority,

            "priority_reason": priority_reason,

            "status": "P0 - Pending Verification",

            "evidence_path": uploaded_file.name
        }

        # -------------------------------------------------
        # 4. Save Record to Database
        # -------------------------------------------------

        try:

            save_detection(data)

            st.success(
                f"✅ Defect record saved successfully "
                f"for **{location_input}**!"
            )

            st.markdown(
                f"""
                **Inspection Details**

                - Unit ID: `{get_device_id()}`
                - Road Category: {road_cat}
                - Pothole Count: {pothole_count}
                - Priority: {priority}
                - Confidence: {confidence:.2f}
                """
            )

            if latitude is not None and longitude is not None:

                st.markdown(
                    f"""
                    **GPS Coordinates:**  
                    `{latitude:.6f}, {longitude:.6f}`
                    """
                )

            else:

                st.info(
                    "GPS coordinates are unavailable. "
                    "This record will not appear as a "
                    "geotagged marker on the GIS map."
                )

        except Exception as e:

            st.error(
                f"Failed to save inspection record: {e}"
            )


# ---------------------------------------------------------
# Footer
# ---------------------------------------------------------

st.markdown("---")

st.caption(
    "MARG KAVACH | AI-Based Road Inspection "
    "& Pothole Maintenance Management System"
)


import streamlit as st
from datetime import datetime
from geopy.geocoders import Nominatim

from database import save_detection, get_device_id


# ---------------------------------------------------------
# 1. PAGE CONFIGURATION
# ---------------------------------------------------------

st.set_page_config(
    page_title="MARG KAVACH - Image Upload & Detection",
    page_icon="📷",
    layout="wide"
)

st.title("📷 Road Inspection Image Upload")

st.markdown(
    """
    Upload road defect images for automated analysis
    and geotagged inspection logging.
    """
)


# ---------------------------------------------------------
# 2. IMAGE UPLOAD
# ---------------------------------------------------------

uploaded_file = st.file_uploader(
    "Choose a road image...",
    type=["jpg", "jpeg", "png"]
)


# Display uploaded image
if uploaded_file is not None:

    st.subheader("🖼️ Uploaded Road Image")

    st.image(
        uploaded_file,
        caption=uploaded_file.name,
        use_container_width=True
    )


# ---------------------------------------------------------
# 3. DEFECT LOCATION & METADATA FORM
# ---------------------------------------------------------

with st.form("detection_form"):

    st.subheader("📍 Defect Location & Metadata")

    # Road location
    location_input = st.text_input(
        "City / Highway / Road Name:",
        value="NH-48 Mumbai Segment-1"
    )

    # Road category
    road_cat = st.selectbox(
        "Road Category:",
        [
            "National Highway (NH)",
            "State Highway (SH)",
            "Urban Express Corridor",
            "Arterial City Road"
        ]
    )

    # Pothole count
    pothole_count = st.number_input(
        "Pothole Count:",
        min_value=1,
        max_value=20,
        value=2,
        step=1
    )

    # Detection confidence
    confidence = st.slider(
        "Detection Confidence:",
        min_value=0.5,
        max_value=1.0,
        value=0.92,
        step=0.01
    )

    # Severity priority
    priority = st.selectbox(
        "IRC:82 Severity Priority:",
        [
            "P0 - Urgent Safety Hazard",
            "P1 - High Priority",
            "P2 - Medium Priority",
            "P3 - Low / Monitor"
        ]
    )

    # Severity justification
    priority_reason = st.text_area(
        "Severity Justification / Notes:",
        value=(
            "Multiple deep potholes on "
            "high-speed lane corridor."
        )
    )

    # Submit button
    submitted = st.form_submit_button(
        "💾 Save Defect Record",
        use_container_width=True
    )


# ---------------------------------------------------------
# 4. PROCESS SUBMISSION
# ---------------------------------------------------------

if submitted:

    if uploaded_file is None:

        st.error(
            "Please upload a road inspection image before saving."
        )

    elif not location_input.strip():

        st.error(
            "Please enter a valid road name or location."
        )

    else:

        # -------------------------------------------------
        # 5. LOCATION GEOCODING
        # -------------------------------------------------

        latitude = None
        longitude = None

        try:

            geolocator = Nominatim(
                user_agent="marg_kavach_upload"
            )

            loc = geolocator.geocode(
                location_input + ", India",
                timeout=10
            )

            if loc:

                latitude = loc.latitude
                longitude = loc.longitude

            else:

                st.warning(
                    "Location could not be geocoded. "
                    "Record will be saved without coordinates."
                )

        except Exception:

            st.warning(
                "Geocoding service is unavailable. "
                "Record will be saved without coordinates."
            )


        # -------------------------------------------------
        # 6. PREPARE DATABASE RECORD
        # -------------------------------------------------

        data = {

            "device_id": get_device_id(),

            "timestamp": datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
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
        # 7. SAVE DEFECT RECORD
        # -------------------------------------------------

        try:

            save_detection(data)

            st.success(
                f"""
                ✅ Defect record saved successfully!

                **Location:** {location_input}

                **Unit ID:** {get_device_id()}

                **Road Category:** {road_cat}

                **Pothole Count:** {pothole_count}

                **Priority:** {priority}

                **Coordinates:** {
                    f"{latitude:.4f}, {longitude:.4f}"
                    if latitude is not None and longitude is not None
                    else "Not available"
                }
                """
            )

        except Exception as e:

            st.error(
                f"Failed to save defect record: {e}"
            )

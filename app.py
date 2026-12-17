import pandas as pd
import streamlit as st

from database import get_device_id, init_db, load_all_detections


# ---------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------
st.set_page_config(
    page_title="MARG KAVACH - AI Pothole Detection",
    page_icon="🛣️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialise database schema safely on startup
init_db()


# ---------------------------------------------------------
# Sidebar Controls & Device Settings
# ---------------------------------------------------------
st.sidebar.title("🛡️ MARG KAVACH")
st.sidebar.markdown("**AI Road Defect Inspection System**")
st.sidebar.markdown("---")
st.sidebar.subheader("📱 Device & Unit Settings")

# Retrieve or generate default unit ID
current_unit_id = get_device_id()

# Input box allowing user to view or customise Inspector/Unit Name
custom_unit = st.sidebar.text_input(
    "Unit / Inspector ID:",
    value=current_unit_id,
    help=(
        "Each device gets an automatic unique ID. Type a custom name "
        "(e.g. Patrol_Unit_1) to tag your device."
    ),
)
st.session_state["device_id"] = custom_unit

# Visibility Mode Selection
view_mode = st.sidebar.radio(
    "Data Visibility Mode:",
    ["My Unit Data Only", "All Units (Global Admin View)"],
    help=(
        "Select 'My Unit Data Only' to isolate data to your device, or "
        "'All Units' to view global inspection data."
    ),
)
show_all = view_mode == "All Units (Global Admin View)"
st.session_state["show_all_data"] = show_all

st.sidebar.markdown("---")
st.sidebar.info(
    f"**Active ID:** `{st.session_state['device_id']}`\n\n"
    f"**Mode:** {'🌐 Global Admin' if show_all else '🔒 Local Unit Only'}"
)


# ---------------------------------------------------------
# Main Page Dashboard Overview
# ---------------------------------------------------------
st.title("🛣️ MARG KAVACH: AI Pothole Detection & Severity Assessment")
st.markdown(
    """
Welcome to **MARG KAVACH**, an automated road condition evaluation system
aligned with **IRC:82-2023** standards. Use the sidebar navigation to access
**Live Monitor**, **Image Upload**, **GIS Road Map**, **Maintenance Queue**, and
**Analytics**.
"""
)

# Load Detections based on active visibility setting
df = load_all_detections(filter_by_device=not show_all)

# Key Metrics Overview
col1, col2, col3, col4 = st.columns(4)

with col1:
    total_defects = len(df) if not df.empty else 0
    st.metric("Total Defects Recorded", total_defects)

with col2:
    p0_count = (
        len(df[df["priority"].str.contains("P0", na=False)])
        if not df.empty and "priority" in df.columns
        else 0
    )
    st.metric("Urgent Hazards (P0)", p0_count)

with col3:
    potholes_sum = (
        int(df["pothole_count"].sum())
        if not df.empty and "pothole_count" in df.columns
        else 0
    )
    st.metric("Total Potholes Counted", potholes_sum)

with col4:
    pending_count = (
        len(df[df["status"].str.contains("Pending", na=False)])
        if not df.empty and "status" in df.columns
        else 0
    )
    st.metric("Pending Verification", pending_count)

st.markdown("---")

# Recent Inspection Logs Table
unit_label = (
    "Global View"
    if show_all
    else f"Unit: {st.session_state['device_id']}"
)
st.subheader(f"📋 Recent Inspection Logs ({unit_label})")

if not df.empty:
    st.dataframe(
        df[
            [
                "id",
                "device_id",
                "timestamp",
                "road_name",
                "road_category",
                "pothole_count",
                "priority",
                "status",
            ]
        ],
        use_container_width=True,
    )
else:
    st.info(
        "No inspection records found for this unit. Upload an image or start "
        "live monitoring to log data!"
    )

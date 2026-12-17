
import streamlit as st
import pandas as pd

from database import (
    init_db,
    load_all_detections,
    get_device_id
)


# ---------------------------------------------------------
# 1. PAGE CONFIGURATION
# ---------------------------------------------------------

st.set_page_config(
    page_title="MARG KAVACH - AI Pothole Detection",
    page_icon="🛣️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ---------------------------------------------------------
# 2. INITIALISE DATABASE
# ---------------------------------------------------------

init_db()


# ---------------------------------------------------------
# 3. SIDEBAR CONTROLS & DEVICE SETTINGS
# ---------------------------------------------------------

st.sidebar.title("🛡️ MARG KAVACH")

st.sidebar.markdown(
    "**AI Road Defect Inspection System**"
)

st.sidebar.markdown("---")

st.sidebar.subheader("📱 Device & Unit Settings")


# Retrieve or generate default unit ID
current_unit_id = get_device_id()


# Custom Inspector / Unit ID
custom_unit = st.sidebar.text_input(
    "Unit / Inspector ID:",
    value=current_unit_id,
    help=(
        "Each device gets an automatic unique ID. "
        "Type a custom name (e.g. Patrol_Unit_1) "
        "to tag your device."
    )
)


# Update active device ID
st.session_state["device_id"] = (
    custom_unit.strip() or current_unit_id
)


# ---------------------------------------------------------
# 4. DATA VISIBILITY MODE
# ---------------------------------------------------------

view_mode = st.sidebar.radio(
    "Data Visibility Mode:",
    [
        "My Unit Data Only",
        "All Units (Global Admin View)"
    ],
    help=(
        "Select 'My Unit Data Only' to isolate data "
        "to your device, or 'All Units' to view "
        "global inspection data."
    )
)


show_all = (
    view_mode == "All Units (Global Admin View)"
)

st.session_state["show_all_data"] = show_all


# ---------------------------------------------------------
# 5. ACTIVE UNIT INFORMATION
# ---------------------------------------------------------

st.sidebar.markdown("---")

active_id = st.session_state["device_id"]

mode_label = (
    "🌐 Global Admin"
    if show_all
    else "🔒 Local Unit Only"
)

st.sidebar.info(
    f"""
    **Active ID:** `{active_id}`

    **Mode:** {mode_label}
    """
)


# ---------------------------------------------------------
# 6. MAIN DASHBOARD OVERVIEW
# ---------------------------------------------------------

st.title(
    "🛣️ MARG KAVACH: AI Pothole Detection & Severity Assessment"
)

st.markdown(
    """
    Welcome to **MARG KAVACH**, an automated road
    condition evaluation system aligned with
    **IRC:82-2023** standards.

    Use the sidebar navigation to access:

    - **Live Monitor**
    - **Image Upload**
    - **GIS Road Map**
    - **Maintenance Queue**
    - **Analytics**
    """
)


# ---------------------------------------------------------
# 7. LOAD DETECTION RECORDS
# ---------------------------------------------------------

df = load_all_detections(
    filter_by_device=not show_all
)


# ---------------------------------------------------------
# 8. KEY METRICS OVERVIEW
# ---------------------------------------------------------

col1, col2, col3, col4 = st.columns(4)


# Total Defects Recorded
with col1:

    total_defects = (
        len(df)
        if not df.empty
        else 0
    )

    st.metric(
        "Total Defects Recorded",
        total_defects
    )


# Urgent Hazards (P0)
with col2:

    p0_count = (
        len(
            df[
                df["priority"].str.contains(
                    "P0",
                    na=False
                )
            ]
        )
        if not df.empty and "priority" in df.columns
        else 0
    )

    st.metric(
        "Urgent Hazards (P0)",
        p0_count
    )


# Total Potholes Counted
with col3:

    potholes_sum = (
        int(df["pothole_count"].sum())
        if not df.empty and "pothole_count" in df.columns
        else 0
    )

    st.metric(
        "Total Potholes Counted",
        potholes_sum
    )


# Pending Verification
with col4:

    pending_count = (
        len(
            df[
                df["status"].str.contains(
                    "Pending",
                    na=False
                )
            ]
        )
        if not df.empty and "status" in df.columns
        else 0
    )

    st.metric(
        "Pending Verification",
        pending_count
    )


st.markdown("---")


# ---------------------------------------------------------
# 9. RECENT INSPECTION LOGS
# ---------------------------------------------------------

unit_label = (
    "Global View"
    if show_all
    else f"Unit: {active_id}"
)

st.subheader(
    f"📋 Recent Inspection Logs ({unit_label})"
)


if not df.empty:

    display_columns = [
        "id",
        "device_id",
        "timestamp",
        "road_name",
        "road_category",
        "pothole_count",
        "priority",
        "status"
    ]

    # Select only columns available in the database
    available_columns = [
        column
        for column in display_columns
        if column in df.columns
    ]

    st.dataframe(
        df[available_columns],
        use_container_width=True,
        hide_index=True
    )

else:

    st.info(
        "No inspection records found for this unit. "
        "Upload an image or start live monitoring "
        "to log data!"
    )


# ---------------------------------------------------------
# 10. DASHBOARD FOOTER
# ---------------------------------------------------------

st.markdown("---")

st.caption(
    "MARG KAVACH | AI-Based Road Defect Inspection "
    "& Maintenance Monitoring System"
)

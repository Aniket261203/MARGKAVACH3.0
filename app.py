
import streamlit as st
import pandas as pd
import os

from database import init_db, load_all_detections, get_device_id


# ---------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------

LOGO_PATH = "logo.png"

st.set_page_config(
    page_title="MARG KAVACH - AI Pothole Detection",
    page_icon=LOGO_PATH if os.path.exists(LOGO_PATH) else "🛣️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ---------------------------------------------------------
# Database Initialization
# ---------------------------------------------------------

init_db()


# ---------------------------------------------------------
# Sidebar: Logo and Device Settings
# ---------------------------------------------------------

if os.path.exists(LOGO_PATH):
    st.sidebar.image(
        LOGO_PATH,
        use_container_width=True
    )

st.sidebar.title("🛡️ MARG KAVACH")
st.sidebar.markdown("**AI Road Defect Inspection System**")
st.sidebar.markdown("---")

st.sidebar.subheader("📱 Device & Unit Settings")

# Retrieve or generate the default Unit ID
current_unit_id = get_device_id()

# Allow the user to customise the Inspector/Unit ID
custom_unit = st.sidebar.text_input(
    "Unit / Inspector ID:",
    value=current_unit_id,
    help=(
        "Each session gets an automatically generated ID. "
        "You can enter a custom name, such as Patrol_Unit_1, "
        "to identify your inspection unit."
    )
)

# Update the active device ID
active_unit_id = custom_unit.strip() or current_unit_id
st.session_state["device_id"] = active_unit_id


# ---------------------------------------------------------
# Data Visibility Mode
# ---------------------------------------------------------

view_mode = st.sidebar.radio(
    "Data Visibility Mode:",
    [
        "My Unit Data Only",
        "All Units (Global Admin View)"
    ],
    help=(
        "Select 'My Unit Data Only' to view records "
        "belonging to your unit."
    )
)

show_all = view_mode == "All Units (Global Admin View)"

st.session_state["show_all_data"] = show_all

st.sidebar.markdown("---")

st.sidebar.info(
    f"**Active ID:** `{active_unit_id}`\n\n"
    f"**Mode:** "
    f"{'🌐 Global Admin' if show_all else '🔒 Local Unit Only'}"
)


# ---------------------------------------------------------
# Main Dashboard Overview
# ---------------------------------------------------------

st.title(
    "🛣️ MARG KAVACH: AI Pothole Detection & Severity Assessment"
)

st.markdown(
    """
    Welcome to **MARG KAVACH**, an AI-based road condition
    inspection and pothole severity assessment system.

    Use the sidebar navigation to access:

    - **Live Monitor**
    - **Image Upload**
    - **GIS Road Map**
    - **Maintenance Queue**
    - **Analytics**

    The system is designed to support road inspection and
    maintenance prioritisation for National Highways,
    State Highways, urban roads and rural roads.
    """
)


# ---------------------------------------------------------
# Load Inspection Records
# ---------------------------------------------------------

df = load_all_detections(
    filter_by_device=not show_all
)


# ---------------------------------------------------------
# Key Metrics Overview
# ---------------------------------------------------------

col1, col2, col3, col4 = st.columns(4)

# Total Defects
with col1:
    total_defects = len(df)
    st.metric(
        label="Total Defects Recorded",
        value=total_defects
    )

# Urgent Hazards (P0)
with col2:
    if not df.empty and "priority" in df.columns:
        p0_count = df["priority"].astype(str).str.contains(
            "P0",
            case=False,
            na=False
        ).sum()
    else:
        p0_count = 0

    st.metric(
        label="Urgent Hazards (P0)",
        value=int(p0_count)
    )

# Total Potholes
with col3:
    if not df.empty and "pothole_count" in df.columns:
        potholes_sum = pd.to_numeric(
            df["pothole_count"],
            errors="coerce"
        ).fillna(0).sum()
    else:
        potholes_sum = 0

    st.metric(
        label="Total Potholes Counted",
        value=int(potholes_sum)
    )

# Pending Verification
with col4:
    if not df.empty and "status" in df.columns:
        pending_count = df["status"].astype(str).str.contains(
            "Pending",
            case=False,
            na=False
        ).sum()
    else:
        pending_count = 0

    st.metric(
        label="Pending Verification",
        value=int(pending_count)
    )


st.markdown("---")


# ---------------------------------------------------------
# Recent Inspection Logs
# ---------------------------------------------------------

if show_all:
    table_title = "📋 Recent Inspection Logs (Global View)"
else:
    table_title = (
        f"📋 Recent Inspection Logs (Unit: {active_unit_id})"
    )

st.subheader(table_title)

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

    # Display only columns available in the database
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
        "Upload an image or start live monitoring to log data!"
    )


# ---------------------------------------------------------
# Footer
# ---------------------------------------------------------

st.markdown("---")

st.caption(
    "MARG KAVACH | AI-Based Road Defect Inspection "
    "& Maintenance Prioritisation System"
)

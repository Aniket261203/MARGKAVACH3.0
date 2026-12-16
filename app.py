import os

import streamlit as st
from PIL import Image

from database import init_db, load_all_detections


LOGO_PATH = os.path.join(os.path.dirname(__file__), "logo.png")
if os.path.exists(LOGO_PATH):
    with Image.open(LOGO_PATH) as image:
        logo_img = image.copy()
else:
    logo_img = "🛣️"

st.set_page_config(
    page_title="MARG KAVACH - AI Pothole Detection",
    page_icon=logo_img,
    layout="wide",
)

init_db()

col_logo, col_title = st.columns([1, 6])
with col_logo:
    if os.path.exists(LOGO_PATH):
        st.image(logo_img, width=110)
    else:
        st.title("🛣️")
with col_title:
    st.title("MARG KAVACH")
    st.markdown(
        "**AI-Powered Pothole Detection & Maintenance Prioritisation System** "
        "*(IRC:82-2023 Aligned)*"
    )

st.markdown("---")

df = load_all_detections()
kpi1, kpi2, kpi3, kpi4 = st.columns(4)
total_defects = len(df)
urgent_p0 = (
    len(df[df["priority"].str.contains("P0", na=False)]) if not df.empty else 0
)
high_p1 = (
    len(df[df["priority"].str.contains("P1", na=False)]) if not df.empty else 0
)
pending_verif = (
    len(df[df["status"].str.contains("Pending", na=False)])
    if not df.empty
    else 0
)

kpi1.metric("Total Defects Logged", total_defects)
kpi2.metric(
    "P0 Urgent Hazards",
    urgent_p0,
    delta="Action Required",
    delta_color="inverse",
)
kpi3.metric("P1 High Priority", high_p1)
kpi4.metric("Pending Verification", pending_verif)

st.subheader("System Quick Guide")
st.info(
    """
Use the sidebar navigation menu to access system modules:
- **1_Live_Monitor**: Real-time webcam / dashcam feed inspection.
- **2_Upload_Inspection**: Batch image and video detection with metadata.
- **3_Road_Map**: Geotagged Folium GIS map of detected road hazards.
- **4_Maintenance_Queue**: P0-P3 severity queue and work order tracking.
- **5_Analytics**: Road agency KPIs and PDF report download.
"""
)
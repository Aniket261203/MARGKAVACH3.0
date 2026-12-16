import os

import plotly.express as px
import streamlit as st

from database import load_all_detections
from reports import generate_pdf_report


st.set_page_config(
    page_title="Analytics & PDF Reports - MARG KAVACH",
    page_icon="📊",
    layout="wide",
)

st.title("Road Distress Analytics & PDF Export")

df = load_all_detections()
if df.empty:
    st.warning(
        "No detection records available in the SQLite database yet. "
        "Run an inspection first."
    )
else:
    column1, column2 = st.columns(2)

    with column1:
        st.subheader("Defect Distribution by Priority")
        priority_figure = px.pie(
            df,
            names="priority",
            color="priority",
            color_discrete_map={
                "P0 - Urgent Safety Hazard": "#FF4B4B",
                "P1 - High Priority": "#FFA500",
                "P2 - Medium Priority": "#1E90FF",
                "P3 - Low / Monitor": "#28A745",
            },
        )
        st.plotly_chart(priority_figure, use_container_width=True)

    with column2:
        st.subheader("Defects Breakdown by Road Category")
        road_figure = px.bar(
            df,
            x="road_category",
            color="priority",
            barmode="group",
            labels={
                "road_category": "Road Class",
                "count": "Defect Count",
            },
        )
        st.plotly_chart(road_figure, use_container_width=True)

    st.markdown("---")
    st.subheader("Export Executive Inspection Report")
    st.markdown(
        "Generate and download a formal IRC:82-2023 aligned PDF report "
        "summarizing recorded road defects for agency submission."
    )
    pdf_output_path = os.path.join("outputs", "inspection_report.pdf")
    generate_column, download_column = st.columns([3, 4])

    with generate_column:
        if st.button("Compile Latest PDF Report"):
            with st.spinner("Querying SQLite database and compiling PDF..."):
                generate_pdf_report(pdf_output_path)
            st.success("PDF report generated successfully!")

    if os.path.exists(pdf_output_path):
        with open(pdf_output_path, "rb") as pdf_file:
            pdf_bytes = pdf_file.read()
        with download_column:
            st.download_button(
                label="Download Executive Inspection Report (PDF)",
                data=pdf_bytes,
                file_name="MARG_KAVACH_Inspection_Report.pdf",
                mime="application/pdf",
            )

    st.markdown("---")
    st.subheader("Geotagged Defect Register")
    st.dataframe(df, use_container_width=True)
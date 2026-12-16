import os

import streamlit as st

from database import load_all_detections, update_defect_status


st.set_page_config(
    page_title="Maintenance Queue - MARG KAVACH",
    page_icon="🛠️",
    layout="wide",
)

st.title("P0-P3 Maintenance Queue & Action Workflow")

df = load_all_detections()
if df.empty:
    st.info("Maintenance queue is currently empty.")
else:
    priority_filter = st.multiselect(
        "Filter by Priority",
        [
            "P0 - Urgent Safety Hazard",
            "P1 - High Priority",
            "P2 - Medium Priority",
            "P3 - Low / Monitor",
        ],
        default=[
            "P0 - Urgent Safety Hazard",
            "P1 - High Priority",
        ],
    )
    filtered_df = (
        df[df["priority"].isin(priority_filter)]
        if priority_filter
        else df
    )

    for _, row in filtered_df.iterrows():
        defect_id = int(row["id"])
        road_name = row["road_name"] or "Unnamed road"
        with st.expander(
            f"[{row['priority']}] Defect #{defect_id} - "
            f"{road_name} ({row['timestamp']})"
        ):
            details_column, evidence_column = st.columns([1, 2])
            with details_column:
                st.write(f"**Road Category:** {row['road_category']}")
                st.write(f"**Priority Reason:** {row['priority_reason'] or '—'}")
                st.write(
                    f"**Pothole Count:** {row['pothole_count']} | "
                    f"**Confidence:** {float(row['confidence']):.2f}"
                )
                st.write(f"**Current Status:** `{row['status']}`")

                new_status = st.selectbox(
                    f"Update Status for ID #{defect_id}",
                    [
                        "P0 - Pending Verification",
                        "Work Order Issued",
                        "Repaired / Closed",
                    ],
                    key=f"status_{defect_id}",
                )
                if st.button(
                    f"Update ID #{defect_id}",
                    key=f"btn_{defect_id}",
                ):
                    update_defect_status(defect_id, new_status)
                    st.success("Status updated successfully!")
                    st.rerun()

            with evidence_column:
                evidence_path = row["evidence_path"]
                if evidence_path and os.path.exists(evidence_path):
                    st.image(
                        evidence_path,
                        caption="Evidence Imagery",
                        use_container_width=True,
                    )
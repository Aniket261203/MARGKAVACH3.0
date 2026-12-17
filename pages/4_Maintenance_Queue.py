
import streamlit as st
import pandas as pd

from database import (
    load_all_detections,
    get_device_id,
    get_connection,
    is_cloud
)


# ---------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------

st.set_page_config(
    page_title="MARG KAVACH - Maintenance Queue",
    page_icon="🛠️",
    layout="wide"
)


# ---------------------------------------------------------
# Page Header
# ---------------------------------------------------------

st.title("🛠️ Repair & Maintenance Queue")

st.markdown(
    """
    Prioritised work order dispatch and road defect
    maintenance tracking for National Highways, State
    Highways, urban roads and rural roads.

    Severity categories should be validated against the
    applicable IRC provisions before operational use.
    """
)


# ---------------------------------------------------------
# Load Inspection Records
# ---------------------------------------------------------

show_all = st.session_state.get("show_all_data", False)

df = load_all_detections(
    filter_by_device=not show_all
)

active_unit = st.session_state.get(
    "device_id",
    get_device_id()
)

view_label = (
    "🌐 All Global Units Data"
    if show_all
    else f"🔒 Unit: {active_unit}"
)

st.caption(f"Currently viewing: **{view_label}**")


# ---------------------------------------------------------
# Check for Available Records
# ---------------------------------------------------------

if df.empty:

    st.info(
        "No defect records currently in the maintenance queue."
    )

else:

    # -----------------------------------------------------
    # 1. Severity Filter & Search Controls
    # -----------------------------------------------------

    col_filter, col_status = st.columns(2)

    priority_options = [
        "P0 - Urgent Safety Hazard",
        "P1 - High Priority",
        "P2 - Medium Priority",
        "P3 - Low / Monitor"
    ]

    status_options = [
        "P0 - Pending Verification",
        "Work Order Issued",
        "Repaired / Closed"
    ]

    with col_filter:
        priority_filter = st.multiselect(
            "Filter by Priority:",
            options=priority_options,
            default=priority_options
        )

    with col_status:
        status_filter = st.multiselect(
            "Filter by Work Status:",
            options=status_options,
            default=status_options
        )

    # -----------------------------------------------------
    # Apply Filters
    # -----------------------------------------------------

    filtered_df = df.copy()

    if "priority" in filtered_df.columns:
        filtered_df = filtered_df[
            filtered_df["priority"].isin(priority_filter)
        ]

    if "status" in filtered_df.columns:
        filtered_df = filtered_df[
            filtered_df["status"].isin(status_filter)
        ]

    # -----------------------------------------------------
    # 2. Priority Summary Cards
    # -----------------------------------------------------

    col1, col2, col3 = st.columns(3)

    if "priority" in filtered_df.columns:
        priority_series = filtered_df["priority"].astype(str)
    else:
        priority_series = pd.Series(dtype=str)

    if "status" in filtered_df.columns:
        status_series = filtered_df["status"].astype(str)
    else:
        status_series = pd.Series(dtype=str)

    with col1:
        p0_count = priority_series.str.contains(
            "P0",
            case=False,
            na=False
        ).sum()

        st.error(
            f"🚨 **P0 Urgent Hazards:** {p0_count}"
        )

    with col2:
        p1_count = priority_series.str.contains(
            "P1",
            case=False,
            na=False
        ).sum()

        st.warning(
            f"⚠️ **P1 High Priority:** {p1_count}"
        )

    with col3:
        closed_count = status_series.str.contains(
            "Repaired",
            case=False,
            na=False
        ).sum()

        st.success(
            f"✅ **Repaired & Closed:** {closed_count}"
        )

    st.markdown("---")

    # -----------------------------------------------------
    # 3. Maintenance Queue Table
    # -----------------------------------------------------

    st.subheader(
        f"📋 Maintenance Task List ({len(filtered_df)} items)"
    )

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

    available_columns = [
        column
        for column in display_columns
        if column in filtered_df.columns
    ]

    st.dataframe(
        filtered_df[available_columns],
        use_container_width=True,
        hide_index=True
    )

    # -----------------------------------------------------
    # 4. Work Order Status Update
    # -----------------------------------------------------

    st.markdown("---")

    st.subheader("✏️ Update Work Order Status")

    if "id" not in filtered_df.columns or filtered_df.empty:

        st.warning(
            "No defect records available for status updates "
            "with the current filters."
        )

    else:

        defect_ids = filtered_df["id"].dropna().tolist()

        with st.form("update_status_form"):

            selected_id = st.selectbox(
                "Select Defect ID to Update:",
                options=defect_ids
            )

            new_status = st.selectbox(
                "New Work Status:",
                [
                    "P0 - Pending Verification",
                    "Work Order Issued",
                    "Repaired / Closed"
                ]
            )

            update_btn = st.form_submit_button(
                "Update Task Status"
            )

        # -------------------------------------------------
        # Save Status Update
        # -------------------------------------------------

        if update_btn:

            conn = None

            try:
                conn = get_connection()
                cursor = conn.cursor()

                placeholder = "%s" if is_cloud() else "?"

                query = (
                    f"UPDATE detections "
                    f"SET status = {placeholder} "
                    f"WHERE id = {placeholder}"
                )

                cursor.execute(
                    query,
                    (new_status, selected_id)
                )

                conn.commit()

                st.success(
                    f"✅ Defect #{selected_id} updated to "
                    f"**{new_status}**!"
                )

                st.rerun()

            except Exception as e:

                if conn is not None:
                    conn.rollback()

                st.error(
                    f"Failed to update status: {e}"
                )

            finally:

                if conn is not None:
                    conn.close()


# ---------------------------------------------------------
# Footer
# ---------------------------------------------------------

st.markdown("---")

st.caption(
    "MARG KAVACH | Road Defect Maintenance "
    "& Work Order Management System"
)

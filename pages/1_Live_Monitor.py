from datetime import datetime
import os

import cv2
import numpy as np
import streamlit as st

from database import save_detection
from src.detector import PotholeDetector
from src.priority_engine import calculate_priority


st.set_page_config(
    page_title="Live Monitor - MARG KAVACH",
    page_icon="🎥",
    layout="wide",
)

st.title("Live Webcam / Dashcam Feed Inspection")
st.markdown("Real-time automated frame processing and hazard alert system.")

road_cat = st.sidebar.selectbox(
    "Road Category",
    [
        "National Highway (NH)",
        "State Highway (SH)",
        "Urban Road",
        "Rural Road",
    ],
)
road_name = st.sidebar.text_input("Road ID / Section", "NH-44 Live Feed")
weather = st.sidebar.selectbox(
    "Weather Condition",
    ["Clear / Dry", "Rainy", "Night / Low Light"],
)

detector = PotholeDetector()
camera_image = st.camera_input("Capture Live Road Frame")

if camera_image is not None:
    bytes_data = camera_image.getvalue()
    cv_img = cv2.imdecode(
        np.frombuffer(bytes_data, np.uint8),
        cv2.IMREAD_COLOR,
    )
    if cv_img is None:
        st.error("Could not decode the captured camera frame.")
    else:
        annotated_img, count, confidence = detector.detect(cv_img)
        priority, reason = calculate_priority(
            count,
            road_cat,
            weather,
            is_wheel_path=True,
            confidence=confidence,
        )

        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Captured Frame")
            st.image(
                cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB),
                use_container_width=True,
            )
        with col2:
            st.subheader("AI Hazard Detection")
            st.image(
                cv2.cvtColor(annotated_img, cv2.COLOR_BGR2RGB),
                use_container_width=True,
            )

        if priority.startswith("P0"):
            st.error(f"🚨 **{priority}**: {reason}")
        else:
            st.warning(f"⚠️ **{priority}**: {reason}")

        if st.button("Log Frame to Database"):
            os.makedirs("outputs/evidence", exist_ok=True)
            image_name = (
                f"webcam_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            )
            evidence_path = os.path.join(
                "outputs",
                "evidence",
                image_name,
            )
            if not cv2.imwrite(evidence_path, annotated_img):
                raise OSError(f"Could not save evidence image: {evidence_path}")

            save_detection(
                {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "source_type": "Live Webcam",
                    "image_name": image_name,
                    "road_category": road_cat,
                    "road_name": road_name,
                    "pothole_count": count,
                    "confidence": confidence,
                    "latitude": 28.6139,
                    "longitude": 77.2090,
                    "priority": priority,
                    "priority_reason": reason,
                    "evidence_path": evidence_path,
                }
            )
            st.success("Record logged successfully to SQLite database!")
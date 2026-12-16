from datetime import datetime
import os
import tempfile

import cv2
import numpy as np
import streamlit as st

from database import save_detection
from src.detector import PotholeDetector
from src.gps import extract_lat_lon
from src.priority_engine import calculate_priority


st.set_page_config(
    page_title="Upload Inspection - MARG KAVACH",
    page_icon="📤",
    layout="wide",
)

st.title("Image & Video Inspection Module")

road_cat = st.sidebar.selectbox(
    "Road Category",
    [
        "National Highway (NH)",
        "State Highway (SH)",
        "Urban Road",
        "Rural Road",
    ],
)
road_name = st.sidebar.text_input("Road Name / Highway ID", "NH-44 Section B")
weather = st.sidebar.selectbox(
    "Weather Condition",
    ["Clear / Dry", "Rainy", "Night / Low Light"],
)
in_wheel_path = st.sidebar.checkbox("Defect in Direct Wheel Path", value=False)

detector = PotholeDetector()
upload_type = st.radio("Select Input Source", ["Image Upload", "Video Upload"])

if upload_type == "Image Upload":
    uploaded_file = st.file_uploader(
        "Upload Road Surface Image",
        type=["jpg", "jpeg", "png"],
    )

    if uploaded_file is not None:
        file_bytes = uploaded_file.getvalue()
        img = cv2.imdecode(
            np.frombuffer(file_bytes, dtype=np.uint8),
            cv2.IMREAD_COLOR,
        )

        if img is None:
            st.error("Could not decode the uploaded image.")
        else:
            suffix = os.path.splitext(uploaded_file.name)[1] or ".jpg"
            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=suffix,
            ) as temp_image:
                temp_image.write(file_bytes)
                temp_image_path = temp_image.name

            try:
                latitude, longitude = extract_lat_lon(temp_image_path)
            finally:
                os.remove(temp_image_path)

            col1, col2 = st.columns(2)
            with col1:
                st.subheader("Original Image")
                st.image(
                    cv2.cvtColor(img, cv2.COLOR_BGR2RGB),
                    use_container_width=True,
                )

                run_detection = st.button("Run AI Pothole Detection")

            if run_detection:
                annotated_img, count, confidence = detector.detect(img)
                priority, reason = calculate_priority(
                    count,
                    road_cat,
                    weather,
                    in_wheel_path,
                    confidence,
                )

                with col2:
                    st.subheader("Detection Output")
                    st.image(
                        cv2.cvtColor(annotated_img, cv2.COLOR_BGR2RGB),
                        use_container_width=True,
                    )
                    st.write(
                        "**GPS Coordinates:** "
                        f"Lat `{latitude if latitude is not None else 'Default (28.6139)'}`, "
                        f"Lon `{longitude if longitude is not None else 'Default (77.2090)'}`"
                    )
                    st.success(f"**Priority:** {priority}")
                    st.info(f"**Reason:** {reason}")

                os.makedirs("outputs/evidence", exist_ok=True)
                evidence_path = os.path.join(
                    "outputs",
                    "evidence",
                    uploaded_file.name,
                )
                if not cv2.imwrite(evidence_path, annotated_img):
                    raise OSError(
                        f"Could not save evidence image: {evidence_path}"
                    )

                save_detection(
                    {
                        "timestamp": datetime.now().strftime(
                            "%Y-%m-%d %H:%M:%S"
                        ),
                        "source_type": "Image Upload",
                        "image_name": uploaded_file.name,
                        "road_category": road_cat,
                        "road_name": road_name,
                        "pothole_count": count,
                        "confidence": confidence,
                        "latitude": (
                            latitude if latitude is not None else 28.6139
                        ),
                        "longitude": (
                            longitude if longitude is not None else 77.2090
                        ),
                        "priority": priority,
                        "priority_reason": reason,
                        "evidence_path": evidence_path,
                    }
                )
                st.toast("Record saved to SQLite database!")

else:
    video_file = st.file_uploader(
        "Upload Dashcam Video",
        type=["mp4", "avi", "mov"],
    )

    if video_file is not None and st.button("Process Video Stream"):
        video_suffix = os.path.splitext(video_file.name)[1] or ".mp4"
        temp_video_path = None
        capture = None
        try:
            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=video_suffix,
            ) as temp_video:
                temp_video.write(video_file.getvalue())
                temp_video_path = temp_video.name

            capture = cv2.VideoCapture(temp_video_path)
            if not capture.isOpened():
                raise OSError("Could not open the uploaded video.")

            frame_count = 0
            frame_placeholder = st.empty()
            while capture.isOpened():
                success, frame = capture.read()
                if not success:
                    break

                frame_count += 1
                if frame_count % 5 == 0:
                    annotated_frame, _, _ = detector.detect(frame)
                    frame_placeholder.image(
                        cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB),
                        use_container_width=True,
                    )

            st.success("Video inspection complete.")
        finally:
            if capture is not None:
                capture.release()
            if temp_video_path is not None and os.path.exists(temp_video_path):
                os.remove(temp_video_path)
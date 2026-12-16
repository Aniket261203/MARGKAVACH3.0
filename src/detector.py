import os
import warnings

import cv2
import numpy as np


class PotholeDetector:
    def __init__(self, model_path="models/best.pt", conf_thresh=0.40):
        self.model_path = model_path
        self.conf_thresh = conf_thresh
        self.model = None

        if os.path.exists(model_path):
            try:
                from ultralytics import YOLO
            except ImportError as error:
                warnings.warn(
                    f"Could not load YOLO weights from {model_path}: {error}",
                    RuntimeWarning,
                )
            else:
                self.model = YOLO(model_path)

    def detect(self, image_input):
        """
        Processes a filepath or BGR NumPy image and returns the annotated image,
        pothole count, and average confidence.
        """
        if isinstance(image_input, str):
            img = cv2.imread(image_input)
        else:
            img = image_input.copy()

        if img is None:
            raise ValueError("Could not decode image input")

        height, width, _ = img.shape

        if self.model is not None:
            results = self.model(img, conf=self.conf_thresh)
            result = results[0]
            boxes = result.boxes
            count = len(boxes)
            confidences = boxes.conf.cpu().numpy() if count > 0 else []
            avg_confidence = (
                float(np.mean(confidences)) if count > 0 else 0.0
            )
            return result.plot(), count, avg_confidence

        annotated_img = img.copy()
        cv2.rectangle(
            annotated_img,
            (int(width * 0.3), int(height * 0.5)),
            (int(width * 0.7), int(height * 0.8)),
            (0, 0, 255),
            3,
        )
        cv2.putText(
            annotated_img,
            "Pothole 0.88 (Simulated)",
            (int(width * 0.3), int(height * 0.5) - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 0, 255),
            2,
        )
        return annotated_img, 1, 0.88
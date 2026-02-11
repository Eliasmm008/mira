"""MIRA Hand Detector — Detects raised hands using OpenVINO person detection.

Uses person-detection-retail-0013 model optimized for Intel CPUs.
Heuristic: if the bounding box of a detected person extends significantly
above the typical head position, a hand is likely raised.

Download model:
    omz_downloader --name person-detection-retail-0013 -o vision/models/
"""

import cv2
import numpy as np

try:
    from openvino.runtime import Core
    OPENVINO_AVAILABLE = True
except ImportError:
    OPENVINO_AVAILABLE = False
    print("[HandDetector] OpenVINO not available — using fallback motion detection")


class HandDetector:
    """Detect people with raised hands in camera frames."""

    def __init__(self, model_path: str = "vision/models/person-detection-retail-0013.xml"):
        self.confidence_threshold = 0.5
        self.compiled = None

        if OPENVINO_AVAILABLE:
            try:
                core = Core()
                model = core.read_model(model_path)
                self.compiled = core.compile_model(model, "CPU")
                self.input_layer = self.compiled.input(0)
                self.output_layer = self.compiled.output(0)
                self.input_shape = self.input_layer.shape  # [1, 3, H, W]
                print(f"[HandDetector] OpenVINO model loaded: {model_path}")
            except Exception as e:
                print(f"[HandDetector] Failed to load model: {e}")
                print("[HandDetector] Falling back to motion detection")

    def detect(self, frame: np.ndarray) -> list[dict]:
        """Detect people and check for raised hands.
        
        Returns list of detections:
            [{"bbox": [x1, y1, x2, y2], "confidence": float, "hand_raised": bool}]
        """
        if self.compiled is not None:
            return self._detect_openvino(frame)
        return self._detect_fallback(frame)

    def _detect_openvino(self, frame: np.ndarray) -> list[dict]:
        """Detection using OpenVINO model."""
        h, w = frame.shape[:2]
        target_h, target_w = self.input_shape[2], self.input_shape[3]

        # Preprocess
        blob = cv2.resize(frame, (target_w, target_h))
        blob = blob.transpose((2, 0, 1))  # HWC → CHW
        blob = blob.reshape(self.input_shape).astype(np.float32)

        # Inference
        results = self.compiled([blob])[self.output_layer]

        detections = []
        for detection in results[0][0]:
            confidence = float(detection[2])
            if confidence < self.confidence_threshold:
                continue

            x1 = max(0, int(detection[3] * w))
            y1 = max(0, int(detection[4] * h))
            x2 = min(w, int(detection[5] * w))
            y2 = min(h, int(detection[6] * h))

            bbox_h = y2 - y1
            bbox_w = x2 - x1

            # Heuristic: raised hand makes the person bbox taller
            # Normal standing ratio ~2.5:1, with raised hand ~3.5:1+
            aspect_ratio = bbox_h / max(bbox_w, 1)
            hand_raised = aspect_ratio > 3.0

            detections.append({
                "bbox": [x1, y1, x2, y2],
                "confidence": confidence,
                "hand_raised": hand_raised,
            })

        return detections

    def _detect_fallback(self, frame: np.ndarray) -> list[dict]:
        """Simple fallback: detect motion in upper part of frame (no model needed)."""
        if not hasattr(self, "_prev_frame"):
            self._prev_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            self._prev_frame = cv2.GaussianBlur(self._prev_frame, (21, 21), 0)
            return []

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (21, 21), 0)

        # Only check upper third of frame (where raised hands appear)
        h = gray.shape[0]
        upper_zone = gray[: h // 3, :]
        prev_upper = self._prev_frame[: h // 3, :]

        diff = cv2.absdiff(prev_upper, upper_zone)
        _, thresh = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)
        motion = cv2.countNonZero(thresh)

        self._prev_frame = gray

        if motion > 500:  # Adjustable threshold
            return [{"bbox": [0, 0, frame.shape[1], h // 3],
                      "confidence": 0.7,
                      "hand_raised": True}]
        return []

    def draw_detections(self, frame: np.ndarray, detections: list[dict]) -> np.ndarray:
        """Draw bounding boxes and labels on frame."""
        annotated = frame.copy()
        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            color = (0, 255, 0) if det["hand_raised"] else (0, 165, 255)
            label = "HAND RAISED!" if det["hand_raised"] else "Person"

            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            cv2.putText(annotated, f"{label} {det['confidence']:.0%}",
                        (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX,
                        0.6, color, 2)

        return annotated

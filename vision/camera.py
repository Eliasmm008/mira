"""MIRA Camera — Logitech C270 HD capture via V4L2."""

import cv2
import numpy as np

from core.config import config


class Camera:
    """Logitech C270 camera wrapper with resource management."""

    def __init__(self):
        self.cap = None

    def open(self):
        """Open camera device."""
        self.cap = cv2.VideoCapture(config.CAMERA_ID)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
        self.cap.set(cv2.CAP_PROP_FPS, config.CAMERA_FPS)

        if not self.cap.isOpened():
            raise RuntimeError(f"Cannot open camera {config.CAMERA_ID}")
        
        print(f"[Camera] Opened /dev/video{config.CAMERA_ID} "
              f"at {config.CAMERA_WIDTH}x{config.CAMERA_HEIGHT} "
              f"@ {config.CAMERA_FPS}fps")

    def read(self) -> np.ndarray:
        """Read a single frame."""
        if self.cap is None:
            raise RuntimeError("Camera not opened. Call open() first.")
        ret, frame = self.cap.read()
        if not ret:
            raise RuntimeError("Cannot read frame from camera")
        return frame

    def read_jpeg(self, quality: int = 70) -> bytes:
        """Read frame and encode as JPEG bytes (for WebSocket streaming)."""
        frame = self.read()
        _, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
        return buffer.tobytes()

    def release(self):
        """Release camera resources."""
        if self.cap is not None:
            self.cap.release()
            self.cap = None
            print("[Camera] Released")

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, *args):
        self.release()


if __name__ == "__main__":
    """Quick test: display camera feed."""
    with Camera() as cam:
        print("Press 'q' to quit")
        while True:
            frame = cam.read()
            cv2.imshow("MIRA Camera Test", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    cv2.destroyAllWindows()

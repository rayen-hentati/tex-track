"""OpenCV QR & barcode capture utility invoked by TexTrack Node-RED pythonshell nodes."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import cv2
import numpy as np

NO_CODE_MESSAGE = "Aucun QR Code détecté"


def decode_image(image: np.ndarray) -> str | None:
    """Attempt QR (OpenCV) and optional 1D/2D barcode (pyzbar) decoding on an image frame."""
    if image is None or image.size == 0:
        return None

    detector = cv2.QRCodeDetector()
    candidates = [image]
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image
    candidates.append(gray)
    candidates.append(cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 21, 5))

    for frame in candidates:
        data, _, _ = detector.detectAndDecode(frame)
        if data and data.strip():
            return data.strip()

    try:
        from pyzbar.pyzbar import decode as zbar_decode  # type: ignore

        for item in zbar_decode(gray):
            text = item.data.decode("utf-8", errors="ignore").strip()
            if text:
                return text
    except ImportError:
        pass

    return None


def capture_from_file(image_path: Path) -> str:
    """Decode a QR or barcode from an image file on disk."""
    image = cv2.imread(str(image_path))
    if image is None:
        return NO_CODE_MESSAGE
    return decode_image(image) or NO_CODE_MESSAGE


def capture_from_camera(camera_index: int = 0, timeout_s: float = 8.0) -> str:
    """Capture frames from a USB/industrial camera until a code is decoded or timeout elapses."""
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        return NO_CODE_MESSAGE

    deadline = time.monotonic() + timeout_s
    try:
        while time.monotonic() < deadline:
            ok, frame = cap.read()
            if not ok or frame is None:
                continue
            decoded = decode_image(frame)
            if decoded:
                return decoded
    finally:
        cap.release()

    return NO_CODE_MESSAGE


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TexTrack OpenCV QR/Barcode Scanner")
    parser.add_argument("--image", type=Path, default=None, help="Optional image file to decode offline")
    parser.add_argument("--camera", type=int, default=0, help="Camera device index (default: 0)")
    parser.add_argument("--timeout", type=float, default=8.0, help="Capture timeout in seconds")
    args = parser.parse_args(argv)

    result = capture_from_file(args.image) if args.image is not None else capture_from_camera(args.camera, args.timeout)
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

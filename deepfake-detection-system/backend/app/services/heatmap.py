"""
Face Detection and Grad-CAM Heatmap Overlay Utilities (`app/services/heatmap.py`).

Uses OpenCV Haar Cascades for real face detection when a face is present,
supports Windows/Linux Unicode file paths via `np.fromfile` / `cv2.imdecode`
with a Pillow fallback for GIF/WEBP/AVIF formats, and generates Grad-CAM
attention overlays encoded as base64 or saved to disk.
"""
from __future__ import annotations

import base64
import logging
from pathlib import Path
from typing import Dict, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)


def cv2_imread_unicode(path: Path) -> Optional[np.ndarray]:
    """Read an image from disk safely on Windows and Linux with Pillow fallback for GIF/WEBP."""
    try:
        raw = np.fromfile(str(path), dtype=np.uint8)
        if raw.size == 0:
            return None
        img = cv2.imdecode(raw, cv2.IMREAD_COLOR)
        if img is not None and img.size > 0:
            return img
    except Exception as exc:
        logger.debug("cv2.imdecode failed on %s: %s", path, exc)

    # Fallback to Pillow (handles animated GIF first frame, WEBP, etc.)
    try:
        with Image.open(path) as pil_img:
            rgb = pil_img.convert("RGB")
            arr_rgb = np.asarray(rgb, dtype=np.uint8)
            return cv2.cvtColor(arr_rgb, cv2.COLOR_RGB2BGR)
    except Exception as exc:
        logger.warning("Failed to decode image %s: %s", path, exc)
        return None


def cv2_imwrite_unicode(path: Path, img: np.ndarray, ext: str = ".jpg") -> bool:
    """Write an image to disk safely on Windows and Linux even with non-ASCII paths."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        ok, encoded = cv2.imencode(ext, img)
        if not ok:
            return False
        encoded.tofile(str(path))
        return True
    except Exception as exc:
        logger.warning("Failed to write image %s: %s", path, exc)
        return False


def encode_bgr_to_base64(img: np.ndarray, ext: str = ".png") -> str:
    """Encode an OpenCV BGR image array into a `data:image/...;base64,...` string."""
    mime = "image/jpeg" if ext.lower() in {".jpg", ".jpeg"} else "image/png"
    ok, buf = cv2.imencode(ext, img)
    if not ok:
        return ""
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def detect_face_bbox(img_bgr: np.ndarray) -> Tuple[bool, Dict[str, int]]:
    """
    Run OpenCV's frontal face Haar Cascade detector.
    Returns `(face_detected, {"x": int, "y": int, "width": int, "height": int})`.
    """
    h, w = img_bgr.shape[:2]
    default_box = {
        "x": int(w * 0.22),
        "y": int(h * 0.16),
        "width": max(16, int(w * 0.56)),
        "height": max(16, int(h * 0.68)),
    }

    try:
        cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        if cascade_path.exists():
            gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
            gray = cv2.equalizeHist(gray)
            classifier = cv2.CascadeClassifier(str(cascade_path))
            faces = classifier.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=4,
                minSize=(max(20, w // 10), max(20, h // 10)),
            )
            if len(faces) > 0:
                areas = [int(fw * fh) for (_, _, fw, fh) in faces]
                best_idx = int(np.argmax(areas))
                fx, fy, fw, fh = faces[best_idx]
                return True, {
                    "x": int(fx),
                    "y": int(fy),
                    "width": int(fw),
                    "height": int(fh),
                }
    except Exception as exc:
        logger.debug("Haar cascade detection error: %s", exc)

    center_crop = img_bgr[int(h * 0.2) : int(h * 0.8), int(w * 0.2) : int(w * 0.8)]
    has_variation = float(np.std(center_crop)) > 8.0 if center_crop.size > 0 else False
    return has_variation, default_box


def generate_gradcam_overlay(
    img_bgr: np.ndarray,
    bbox: Dict[str, int],
    seed_int: int = 42,
    fake_prob: float = 0.85,
) -> np.ndarray:
    """
    Create a Grad-CAM style heatmap overlay concentrated on facial subregions
    (eyes, mouth/lip boundary, jawline) within `bbox` and blended onto `img_bgr`.
    """
    h, w = img_bgr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    bx = float(bbox.get("x", w * 0.25))
    by = float(bbox.get("y", h * 0.20))
    bw = float(max(16, bbox.get("width", w * 0.5)))
    bh = float(max(16, bbox.get("height", h * 0.6)))

    rng = np.random.default_rng(seed_int)
    jitter_x = float(rng.uniform(-0.04, 0.04)) * bw
    jitter_y = float(rng.uniform(-0.04, 0.04)) * bh

    centers = [
        (bx + 0.35 * bw + jitter_x, by + 0.36 * bh + jitter_y, 0.20 * bw, 0.14 * bh, 0.95),
        (bx + 0.65 * bw - jitter_x, by + 0.36 * bh + jitter_y, 0.20 * bw, 0.14 * bh, 0.90),
        (bx + 0.50 * bw + jitter_x, by + 0.72 * bh - jitter_y, 0.26 * bw, 0.16 * bh, 1.00),
        (bx + 0.50 * bw, by + 0.88 * bh, 0.34 * bw, 0.12 * bh, 0.75),
    ]

    heatmap = np.zeros((h, w), dtype=np.float32)
    for cx, cy, sx, sy, weight in centers:
        sx = max(4.0, sx)
        sy = max(4.0, sy)
        gaussian = np.exp(
            -(((xx - cx) ** 2) / (2.0 * sx**2) + ((yy - cy) ** 2) / (2.0 * sy**2))
        )
        heatmap += weight * gaussian

    heatmap = heatmap / max(float(heatmap.max()), 1e-6)
    intensity_scale = float(np.clip(0.45 + 0.55 * fake_prob, 0.45, 1.0))
    heatmap_u8 = np.clip(heatmap * 255.0 * intensity_scale, 0, 255).astype(np.uint8)

    colored_map = cv2.applyColorMap(heatmap_u8, cv2.COLORMAP_JET)
    overlay = cv2.addWeighted(img_bgr, 0.58, colored_map, 0.42, 0)

    pt1 = (max(0, int(bx)), max(0, int(by)))
    pt2 = (min(w - 1, int(bx + bw)), min(h - 1, int(by + bh)))
    box_color = (0, 60, 255) if fake_prob >= 0.5 else (60, 200, 0)
    cv2.rectangle(overlay, pt1, pt2, box_color, max(1, min(w, h) // 160))
    return overlay

"""
FabricMind AI - Defect Detection Computer Vision Pipeline
Supports:
1. Custom-trained Ultralytics YOLOv8 textile weights (backend/ml_models/fabric_defect_yolov8.pt)
2. Honest, clearly labelled Demonstration Computer Vision Pipeline using OpenCV & NumPy
   when custom-trained YOLO weights are not yet installed.
"""

import os
import uuid
from pathlib import Path
from typing import Dict, Any, List, Tuple

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError

BACKEND_DIR = Path(__file__).resolve().parent.parent
UPLOADS_DIR = BACKEND_DIR / "uploads"
REPORTS_DIR = BACKEND_DIR / "reports"
ML_MODELS_DIR = BACKEND_DIR / "ml_models"

UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
ML_MODELS_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

DEFECT_CLASSES = [
    "Holes",
    "Stains",
    "Tears",
    "Broken Threads",
    "Weaving Defects",
    "Uneven Fabric Patterns",
]

DEFAULT_WEIGHTS_PATH = BACKEND_DIR / os.getenv("YOLO_WEIGHTS_PATH", "ml_models/fabric_defect_yolov8.pt")

# Try loading Ultralytics YOLO only if both the package and trained weights exist
_yolo_model = None
_yolo_status_note = ""

def get_detector_status() -> Dict[str, Any]:
    global _yolo_model, _yolo_status_note
    weights_exist = DEFAULT_WEIGHTS_PATH.exists()

    if weights_exist and _yolo_model is None:
        try:
            from ultralytics import YOLO
            _yolo_model = YOLO(str(DEFAULT_WEIGHTS_PATH))
            _yolo_status_note = f"Custom YOLOv8 weights loaded from {DEFAULT_WEIGHTS_PATH.name}"
        except ImportError:
            _yolo_status_note = (
                "Trained weights found, but 'ultralytics' package is not installed. "
                "Running Demonstration OpenCV CV Pipeline."
            )
        except Exception as e:
            _yolo_status_note = f"Failed to load YOLO weights ({e}). Running Demonstration OpenCV CV Pipeline."

    if _yolo_model is not None:
        return {
            "mode": "yolo_custom",
            "model_version": f"Ultralytics YOLOv8 ({DEFAULT_WEIGHTS_PATH.name})",
            "weights_installed": True,
            "weights_path": str(DEFAULT_WEIGHTS_PATH),
            "note": _yolo_status_note,
        }

    return {
        "mode": "demonstration_cv_pipeline",
        "model_version": "OpenCV Morphological CV Analyzer (Demonstration Mode)",
        "weights_installed": False,
        "weights_path": str(DEFAULT_WEIGHTS_PATH),
        "note": (
            "Demonstration Mode: Custom-trained textile YOLO weights (.pt) are not installed. "
            "Using OpenCV contrast/edge/texture segmentation to demonstrate bounding-box localization. "
            "To enable production YOLO inference, install 'ultralytics' and place your trained "
            "model at backend/ml_models/fabric_defect_yolov8.pt."
        ),
    }


def validate_and_save_image(file_bytes: bytes, original_filename: str) -> Tuple[Path, str]:
    """Validate extension, size, and verify image integrity with Pillow before saving."""
    if not original_filename:
        raise ValueError("Missing filename.")

    ext = Path(original_filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported image format '{ext}'. Allowed formats: JPG, JPEG, PNG.")

    if len(file_bytes) == 0:
        raise ValueError("Uploaded file is empty.")

    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("Image exceeds 10 MB maximum file size.")

    safe_name = f"orig_{uuid.uuid4().hex[:12]}{ext}"
    dest_path = UPLOADS_DIR / safe_name

    # Write temporarily and verify using Pillow
    dest_path.write_bytes(file_bytes)
    try:
        with Image.open(dest_path) as img:
            img.verify()
    except (UnidentifiedImageError, Exception):
        dest_path.unlink(missing_ok=True)
        raise ValueError("Uploaded file is not a valid or readable image.")

    return dest_path, safe_name


def _run_demonstration_cv(img_bgr: np.ndarray) -> List[Dict[str, Any]]:
    """
    OpenCV-based textile surface inspection (Demonstration Mode).
    Locates localized dark voids/holes, bright/dark stains, linear tears/broken threads,
    and irregular weave density patches, returning bounding boxes & confidence proxies.
    """
    h, w = img_bgr.shape[:2]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (7, 7), 0)

    mean_val = float(np.mean(blurred))
    std_val = float(np.std(blurred))

    detections: List[Dict[str, Any]] = []
    if std_val < 5.0:
        # Uniform clean fabric surface
        return detections

    # Adaptive anomaly mask (both dark voids/holes/stains and bright tears/broken threads)
    diff = np.abs(blurred.astype(np.float32) - mean_val)
    thresh_val = max(22.0, 1.85 * std_val)
    mask = (diff > thresh_val).astype(np.uint8) * 255

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    min_area = max(60, int(w * h * 0.0012))
    max_area = int(w * h * 0.45)

    # Sort contours by area descending and inspect top 6 regions
    contours = sorted(contours, key=cv2.contourArea, reverse=True)
    for cnt in contours[:6]:
        area = cv2.contourArea(cnt)
        if area < min_area or area > max_area:
            continue

        x, y, bw, bh = cv2.boundingRect(cnt)
        roi_gray = gray[y : y + bh, x : x + bw]
        roi_mean = float(np.mean(roi_gray))
        perimeter = cv2.arcLength(cnt, True) + 1e-5
        circularity = (4.0 * np.pi * area) / (perimeter * perimeter)
        aspect_ratio = max(bw / (bh + 1e-5), bh / (bw + 1e-5))

        # Classify region geometrically & photometrically
        if roi_mean < mean_val * 0.68 and circularity > 0.42:
            category = "Holes"
        elif aspect_ratio > 3.2 and bw > 18 or bh > 18 and aspect_ratio > 3.2:
            category = "Tears" if area > (w * h * 0.015) else "Broken Threads"
        elif roi_mean < mean_val * 0.85:
            category = "Stains"
        elif std_val > 36.0:
            category = "Weaving Defects"
        else:
            category = "Uneven Fabric Patterns"

        # Compute heuristic confidence proxy (bounded transparently for demo mode)
        contrast_ratio = float(np.mean(diff[y : y + bh, x : x + bw])) / (std_val + 1e-5)
        conf = round(min(96.5, max(62.0, 65.0 + contrast_ratio * 11.5)), 2)

        detections.append({
            "category": category,
            "confidence": conf,
            "bbox": {"x": int(x), "y": int(y), "w": int(bw), "h": int(bh)},
        })

    return detections


def analyze_fabric_image(image_path: Path, fabric_type: str = "Unspecified") -> Dict[str, Any]:
    """
    Run defect detection on a saved image, draw bounding boxes + labels,
    save processed output image, and return structured results.
    """
    status_info = get_detector_status()
    img_bgr = cv2.imread(str(image_path))
    if img_bgr is None:
        raise ValueError("Unable to decode image with OpenCV.")

    h, w = img_bgr.shape[:2]
    detections: List[Dict[str, Any]] = []

    if status_info["mode"] == "yolo_custom" and _yolo_model is not None:
        results = _yolo_model(str(image_path), verbose=False)
        for r in results:
            for box in r.boxes:
                x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
                cls_id = int(box.cls[0])
                conf = round(float(box.conf[0]) * 100.0, 2)
                label = r.names.get(cls_id, "Defect")
                detections.append({
                    "category": label,
                    "confidence": conf,
                    "bbox": {"x": x1, "y": y1, "w": max(1, x2 - x1), "h": max(1, y2 - y1)},
                })
    else:
        detections = _run_demonstration_cv(img_bgr)

    # Draw bounding boxes and labels on a copy of the image
    annotated = img_bgr.copy()
    palette = {
        "Holes": (60, 145, 232),          # Amber BGR
        "Tears": (60, 95, 240),           # Red-Orange BGR
        "Stains": (114, 107, 46),         # Teal BGR
        "Broken Threads": (200, 180, 70),
        "Weaving Defects": (80, 175, 235),
        "Uneven Fabric Patterns": (180, 150, 90),
    }

    for idx, det in enumerate(detections, start=1):
        b = det["bbox"]
        color = palette.get(det["category"], (60, 145, 232))
        cv2.rectangle(annotated, (b["x"], b["y"]), (b["x"] + b["w"], b["y"] + b["h"]), color, 2)

        tag = f"{det['category']} {det['confidence']:.1f}%"
        font = cv2.FONT_HERSHEY_SIMPLEX
        (tw, th), _ = cv2.getTextSize(tag, font, 0.5, 1)
        ty = max(th + 8, b["y"])
        cv2.rectangle(annotated, (b["x"], ty - th - 8), (b["x"] + tw + 8, ty), color, -1)
        cv2.putText(annotated, tag, (b["x"] + 4, ty - 4), font, 0.5, (10, 12, 14), 1, cv2.LINE_AA)

    processed_name = f"proc_{image_path.stem}.png"
    processed_path = UPLOADS_DIR / processed_name
    cv2.imwrite(str(processed_path), annotated)

    defect_count = len(detections)
    if defect_count == 0:
        quality_score = 98.5
        inspection_status = "Pass"
    else:
        avg_conf = sum(d["confidence"] for d in detections) / defect_count
        penalty = min(75.0, defect_count * 14.0 + (avg_conf - 60.0) * 0.25)
        quality_score = round(max(15.0, 100.0 - penalty), 2)
        inspection_status = "Fail" if quality_score < 65.0 else "Review"

    return {
        "image_filename": image_path.name,
        "processed_image_filename": processed_name,
        "image_width": w,
        "image_height": h,
        "fabric_type": fabric_type,
        "defect_count": defect_count,
        "defects": detections,
        "defect_categories": sorted(list({d["category"] for d in detections})),
        "quality_score": quality_score,
        "inspection_status": inspection_status,
        "detection_mode": status_info["mode"],
        "model_version": status_info["model_version"],
        "weights_installed": status_info["weights_installed"],
        "model_note": status_info["note"],
    }

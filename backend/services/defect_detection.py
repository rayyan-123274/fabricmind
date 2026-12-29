"""
FabricMind AI - Pixel-Level Defect Segmentation & Inspection Pipeline
Supports:
1. Custom-trained Ultralytics YOLOv8 Instance Segmentation / Detection weights
   (backend/ml_models/fabric_defect_yolov8.pt) with configurable thresholds
2. Multi-cue Pixel-Level OpenCV Segmentation Pipeline (bilateral denoise, 2D quadratic
   illumination normalization, CLAHE + unsharp preprocessing, reflect-padded FFT
   periodic weave suppression, directional Gabor + structure-tensor coherency analysis,
   CIELAB chromaticity anomaly, hysteresis pixel masking, and watershed separation)
"""

import math
import os
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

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
    "Fabric Stains",
    "Broken Threads",
    "Missing Threads",
    "Small Holes",
    "Large Holes",
    "Fabric Tears",
    "Surface Damage",
    "Colour Defects",
]

DEFECT_COLORS_BGR: Dict[str, Tuple[int, int, int]] = {
    "Fabric Stains": (38, 138, 245),    # Amber / Orange (#F58A26)
    "Broken Threads": (245, 198, 45),   # Cyan-Blue (#2DC6F5)
    "Missing Threads": (235, 115, 165), # Lavender / Purple (#A573EB)
    "Small Holes": (75, 75, 245),       # Coral Red (#F54B4B)
    "Large Holes": (32, 32, 210),       # Deep Crimson (#D22020)
    "Fabric Tears": (180, 50, 230),     # Magenta (#E632B4)
    "Surface Damage": (45, 200, 120),   # Emerald Green (#78C82D)
    "Colour Defects": (210, 185, 30),   # Teal (#1EB9D2)
}


def _bgr_to_hex(bgr: Tuple[int, int, int]) -> str:
    b, g, r = bgr
    return f"#{r:02X}{g:02X}{b:02X}"


DEFECT_COLORS_HEX: Dict[str, str] = {k: _bgr_to_hex(v) for k, v in DEFECT_COLORS_BGR.items()}

DEFAULT_WEIGHTS_PATH = BACKEND_DIR / os.getenv("YOLO_WEIGHTS_PATH", "ml_models/fabric_defect_yolov8.pt")
YOLO_CONF_THRESHOLD = float(os.getenv("YOLO_CONF_THRESHOLD", "0.32"))
YOLO_IOU_THRESHOLD = float(os.getenv("YOLO_IOU_THRESHOLD", "0.45"))
YOLO_IMGSZ = int(os.getenv("YOLO_IMGSZ", "960"))

_YOLO_CLASS_ALIASES = {
    "stain": "Fabric Stains",
    "stains": "Fabric Stains",
    "fabric stain": "Fabric Stains",
    "fabric stains": "Fabric Stains",
    "oil stain": "Fabric Stains",
    "broken thread": "Broken Threads",
    "broken threads": "Broken Threads",
    "broken yarn": "Broken Threads",
    "snag": "Broken Threads",
    "missing thread": "Missing Threads",
    "missing threads": "Missing Threads",
    "missing pick": "Missing Threads",
    "missing end": "Missing Threads",
    "small hole": "Small Holes",
    "small holes": "Small Holes",
    "pinhole": "Small Holes",
    "large hole": "Large Holes",
    "large holes": "Large Holes",
    "hole": "Large Holes",
    "holes": "Large Holes",
    "tear": "Fabric Tears",
    "tears": "Fabric Tears",
    "fabric tear": "Fabric Tears",
    "fabric tears": "Fabric Tears",
    "rip": "Fabric Tears",
    "surface damage": "Surface Damage",
    "abrasion": "Surface Damage",
    "weaving defect": "Surface Damage",
    "weaving defects": "Surface Damage",
    "colour defect": "Colour Defects",
    "color defect": "Colour Defects",
    "colour defects": "Colour Defects",
    "color defects": "Colour Defects",
    "uneven fabric patterns": "Colour Defects",
    "dye streak": "Colour Defects",
}

_yolo_model = None
_yolo_status_note = ""


def _map_yolo_class(raw_label: str) -> str:
    norm = str(raw_label).strip().lower().replace("_", " ").replace("-", " ")
    if norm in _YOLO_CLASS_ALIASES:
        return _YOLO_CLASS_ALIASES[norm]
    return raw_label if raw_label in DEFECT_CLASSES else str(raw_label).strip().title()


def get_detector_status() -> Dict[str, Any]:
    global _yolo_model, _yolo_status_note
    weights_exist = DEFAULT_WEIGHTS_PATH.exists()

    if weights_exist and _yolo_model is None:
        try:
            from ultralytics import YOLO

            _yolo_model = YOLO(str(DEFAULT_WEIGHTS_PATH))
            is_seg = getattr(_yolo_model, "task", "") == "segment"
            _yolo_status_note = (
                f"Custom YOLOv8 {'Instance Segmentation' if is_seg else 'Detection'} "
                f"weights loaded from {DEFAULT_WEIGHTS_PATH.name} "
                f"(imgsz={YOLO_IMGSZ}, conf={YOLO_CONF_THRESHOLD}, iou={YOLO_IOU_THRESHOLD})."
            )
        except ImportError:
            _yolo_status_note = (
                "Trained weights found, but 'ultralytics' package is not installed. "
                "Running Pixel-Level OpenCV Segmentation Pipeline."
            )
        except Exception as e:
            _yolo_status_note = f"Failed to load YOLO weights ({e}). Running Pixel-Level OpenCV Segmentation Pipeline."

    if _yolo_model is not None:
        is_seg = getattr(_yolo_model, "task", "") == "segment"
        return {
            "mode": "yolo_custom_seg" if is_seg else "yolo_custom",
            "model_version": f"Ultralytics YOLOv8{'-Seg' if is_seg else ''} ({DEFAULT_WEIGHTS_PATH.name})",
            "weights_installed": True,
            "weights_path": str(DEFAULT_WEIGHTS_PATH),
            "defect_classes": DEFECT_CLASSES,
            "color_palette": DEFECT_COLORS_HEX,
            "note": _yolo_status_note,
        }

    return {
        "mode": "opencv_pixel_segmentation",
        "model_version": "FabricMind Pixel-Level OpenCV Segmentation Engine v2.0",
        "weights_installed": False,
        "weights_path": str(DEFAULT_WEIGHTS_PATH),
        "defect_classes": DEFECT_CLASSES,
        "color_palette": DEFECT_COLORS_HEX,
        "note": (
            "Active CPU Pipeline: Multi-cue pixel-level OpenCV segmentation "
            "(2D lighting normalization, FFT periodic-weave suppression, Gabor/coherency, "
            "CIELAB chromaticity, hysteresis & watershed splitting). "
            "To enable YOLOv8-Seg weights, install 'ultralytics' and place trained .pt weights "
            "at backend/ml_models/fabric_defect_yolov8.pt."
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

    dest_path.write_bytes(file_bytes)
    try:
        with Image.open(dest_path) as img:
            img.verify()
    except (UnidentifiedImageError, Exception):
        dest_path.unlink(missing_ok=True)
        raise ValueError("Uploaded file is not a valid or readable image.")

    return dest_path, safe_name


def _fit_robust_quad_surface(img_2d: np.ndarray, stride: int = 12) -> np.ndarray:
    """2-pass trimmed 2D quadratic surface fit for uneven illumination without dark-hole halos."""
    h, w = img_2d.shape
    ys = np.arange(0, h, max(1, stride))
    xs = np.arange(0, w, max(1, stride))
    yy, xx = np.meshgrid(ys, xs, indexing="ij")
    yn = (yy / max(1.0, h - 1.0)) * 2.0 - 1.0
    xn = (xx / max(1.0, w - 1.0)) * 2.0 - 1.0
    z = img_2d[yy, xx].ravel().astype(np.float64)

    X = np.column_stack([
        np.ones_like(xn.ravel()),
        xn.ravel(),
        yn.ravel(),
        xn.ravel() ** 2,
        xn.ravel() * yn.ravel(),
        yn.ravel() ** 2,
    ])
    coef, _, _, _ = np.linalg.lstsq(X, z, rcond=None)
    for _ in range(2):
        resid = z - (X @ coef)
        med_r = np.median(resid)
        mad = np.median(np.abs(resid - med_r)) + 1e-6
        inliers = np.abs(resid - med_r) <= 2.0 * 1.4826 * mad
        if np.sum(inliers) >= 24:
            coef, _, _, _ = np.linalg.lstsq(X[inliers], z[inliers], rcond=None)

    fy = (np.arange(h, dtype=np.float64) / max(1.0, h - 1.0)) * 2.0 - 1.0
    fx = (np.arange(w, dtype=np.float64) / max(1.0, w - 1.0)) * 2.0 - 1.0
    gy, gx = np.meshgrid(fy, fx, indexing="ij")
    surf = (
        coef[0]
        + coef[1] * gx
        + coef[2] * gy
        + coef[3] * (gx ** 2)
        + coef[4] * gx * gy
        + coef[5] * (gy ** 2)
    )
    return surf.astype(np.float32)


def _suppress_periodic_weave(L_2d: np.ndarray) -> np.ndarray:
    """Suppress periodic weave spikes in 2D FFT using reflect-101 padding."""
    f = L_2d.astype(np.float32)
    h, w = f.shape
    pad = max(16, min(h, w) // 10)
    f_pad = cv2.copyMakeBorder(f, pad, pad, pad, pad, cv2.BORDER_REFLECT_101)
    hp, wp = f_pad.shape
    mean_v = float(np.mean(f_pad))

    F = np.fft.fftshift(np.fft.fft2(f_pad - mean_v))
    log_mag = np.log1p(np.abs(F)).astype(np.float32)
    cy, cx = hp // 2, wp // 2
    yy, xx = np.ogrid[:hp, :wp]
    r2 = (yy - cy) ** 2 + (xx - cx) ** 2

    bg_spec = cv2.GaussianBlur(log_mag, (21, 21), 0)
    excess = log_mag - bg_spec
    mid_band = r2 > max(36, (min(hp, wp) // 20) ** 2)
    med_ex = float(np.median(excess[mid_band]))
    mad_ex = float(np.median(np.abs(excess[mid_band] - med_ex))) * 1.4826 + 1e-4

    spike_mask = (excess > max(1.20, med_ex + 3.6 * mad_ex)) & mid_band
    if np.sum(spike_mask) > 0:
        notch = cv2.dilate(spike_mask.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        F[notch] *= 0.05

    dewoven_pad = np.real(np.fft.ifft2(np.fft.ifftshift(F))).astype(np.float32) + mean_v
    return dewoven_pad[pad : pad + h, pad : pad + w]


def _zero_border(arr: np.ndarray, margin: int) -> np.ndarray:
    if margin <= 0:
        return arr
    out = arr.copy()
    out[:margin, :] = 0
    out[-margin:, :] = 0
    out[:, :margin] = 0
    out[:, -margin:] = 0
    return out


def preprocess_fabric_image(img_bgr: np.ndarray) -> Dict[str, Any]:
    """
    OpenCV preprocessing pipeline:
    bilateral noise reduction, 2D quadratic lighting correction, CLAHE contrast
    enhancement, and mild unsharp-mask sharpening.
    """
    denoised = cv2.bilateralFilter(img_bgr, d=5, sigmaColor=24, sigmaSpace=24)
    lab = cv2.cvtColor(denoised, cv2.COLOR_BGR2LAB).astype(np.float32)
    L, a, b = lab[:, :, 0], lab[:, :, 1], lab[:, :, 2]

    stride = max(6, min(img_bgr.shape[:2]) // 40)
    L_bg = _fit_robust_quad_surface(L, stride=stride)
    L_med_global = float(np.median(L))
    L_norm = np.clip(L - L_bg + L_med_global, 0.0, 255.0)

    a_bg = _fit_robust_quad_surface(a, stride=stride)
    b_bg = _fit_robust_quad_surface(b, stride=stride)

    lab_enh = lab.copy()
    clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
    lab_enh[:, :, 0] = clahe.apply(L_norm.astype(np.uint8)).astype(np.float32)
    bgr_enh = cv2.cvtColor(lab_enh.astype(np.uint8), cv2.COLOR_LAB2BGR)
    blur = cv2.GaussianBlur(bgr_enh, (0, 0), 1.1)
    bgr_sharp = cv2.addWeighted(bgr_enh, 1.22, blur, -0.22, 0)

    return {
        "denoised": denoised,
        "processed_bgr": bgr_sharp,
        "L_norm": L_norm,
        "a": a,
        "b": b,
        "a_bg": a_bg,
        "b_bg": b_bg,
    }


def _watershed_split_component(comp: np.ndarray, min_area: int) -> List[np.ndarray]:
    """Separate closely spaced defects only when a true neck bottleneck exists between distance peaks."""
    area = int(np.sum(comp))
    if area <= 400:
        return [comp]

    dist = cv2.distanceTransform(comp, cv2.DIST_L2, 5)
    dist_sm = cv2.GaussianBlur(dist, (5, 5), 0)
    max_d = float(dist_sm.max())
    if max_d < 7.0:
        return [comp]

    min_sep = max(13, int(max_d * 1.25) | 1)
    local_max_vals = cv2.dilate(dist_sm, np.ones((min_sep, min_sep), np.uint8))
    local_max = (dist_sm == local_max_vals) & (dist_sm >= max(6.0, 0.45 * max_d))
    pk_num, pk_markers = cv2.connectedComponents(local_max.astype(np.uint8))
    if pk_num <= 2:
        return [comp]

    centers: List[Tuple[int, int]] = []
    for k in range(1, pk_num):
        ys, xs = np.where(pk_markers == k)
        if len(ys) > 0:
            centers.append((int(round(float(np.mean(ys)))), int(round(float(np.mean(xs))))))

    has_deep_neck = False
    for i in range(len(centers)):
        for j in range(i + 1, len(centers)):
            r0, c0 = centers[i]
            r1, c1 = centers[j]
            ts = np.linspace(0.0, 1.0, 20)
            vals = [float(dist_sm[int(round(r0 + t * (r1 - r0))), int(round(c0 + t * (c1 - c0)))]) for t in ts]
            peak_min = min(float(dist_sm[r0, c0]), float(dist_sm[r1, c1]))
            if min(vals) < 0.45 * peak_min:
                has_deep_neck = True
                break
        if has_deep_neck:
            break

    if not has_deep_neck:
        return [comp]

    markers = pk_markers.copy()
    markers[comp == 0] = pk_num
    relief = np.clip((dist_sm.max() - dist_sm) * (255.0 / max(1e-5, dist_sm.max())), 0, 255).astype(np.uint8)
    ws = cv2.watershed(cv2.merge([relief, relief, relief]), markers.astype(np.int32))
    parts: List[np.ndarray] = []
    for m_id in range(1, pk_num):
        sub = ((ws == m_id) & (comp > 0)).astype(np.uint8)
        if int(np.sum(sub)) >= min_area:
            parts.append(sub)
    return parts if parts else [comp]


def _classify_defect_region(
    mean_dL: float,
    mean_dL_loc: float,
    core_dL: float,
    L_mad: float,
    mean_dC: float,
    max_dC: float,
    dC_med: float,
    dC_mad: float,
    mean_tex: float,
    max_tex: float,
    elongation: float,
    minor_ax: float,
    solidity: float,
    circularity: float,
    area_px: float,
    area_ratio: float,
    min_dim: int,
) -> str:
    """Classify a segmented defect contour into one of the 8 textile defect categories."""
    if (mean_tex >= 0.65 or max_tex >= 1.5) and mean_dL > -35.0 and (elongation >= 1.8 or abs(mean_dL_loc) > 12.0):
        return "Missing Threads" if (mean_dL_loc < -18.0 and solidity < 0.75) else "Broken Threads"

    if mean_dC > max(11.0, dC_med + 4.8 * dC_mad) and mean_dL > -35.0:
        return "Colour Defects" if (abs(mean_dL) < 18.0 or area_ratio > 0.015) else "Fabric Stains"

    if elongation >= 3.2 and minor_ax <= max(18.0, 0.03 * min_dim):
        if mean_dL < -15.0 and solidity < 0.75:
            return "Missing Threads"
        if mean_dL < -32.0 and minor_ax > 8.0:
            return "Fabric Tears"
        return "Broken Threads"

    if mean_dL < -32.0 or core_dL < -max(44.0, 5.5 * L_mad):
        if area_ratio >= 0.008 or area_px >= 3200:
            if elongation >= 2.3 and solidity < 0.72:
                return "Fabric Tears"
            return "Large Holes"
        if circularity >= 0.35 or solidity >= 0.65:
            return "Small Holes"
        return "Fabric Tears"

    if mean_dL < -10.0 and mean_dC > 4.5:
        return "Fabric Stains"
    if mean_dC > 8.0 or max_dC > 14.0:
        return "Colour Defects"
    if elongation >= 2.2:
        return "Broken Threads"
    return "Surface Damage"


def _run_pixel_segmentation_cv(img_bgr: np.ndarray, prep: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """
    Multi-cue pixel-level OpenCV segmentation producing exact defect contours,
    bounding boxes, centroids, pixel areas, and calibrated 0-100 confidence scores.
    """
    h, w = img_bgr.shape[:2]
    if prep is None:
        prep = preprocess_fabric_image(img_bgr)

    L_norm = prep["L_norm"]
    a, b = prep["a"], prep["b"]
    a_bg, b_bg = prep["a_bg"], prep["b_bg"]

    border_m = max(10, int(0.018 * min(h, w))) if min(h, w) >= 120 else 4

    L_dewoven = _suppress_periodic_weave(L_norm)

    L_med = float(np.median(L_norm))
    L_mad = max(3.5, float(np.median(np.abs(L_norm - L_med))) * 1.4826)
    dL_raw = L_norm - L_med
    dL_raw_abs = np.abs(dL_raw)

    k_fold = max(41, (min(h, w) // 9) | 1)
    L_fold_bg = cv2.GaussianBlur(L_dewoven, (k_fold, k_fold), 0)
    dL_local = cv2.GaussianBlur(L_dewoven - L_fold_bg, (9, 9), 0)
    dL_local_mad = max(3.5, float(np.median(np.abs(dL_local - np.median(dL_local)))) * 1.4826)

    da = a - a_bg
    db = b - b_bg
    dC = np.sqrt(da ** 2 + db ** 2)
    dC_med = float(np.median(dC))
    dC_mad = max(1.8, float(np.median(np.abs(dC - dC_med))) * 1.4826)

    angles = [0.0, np.pi / 4.0, np.pi / 2.0, 3.0 * np.pi / 4.0]
    gstack = []
    for theta in angles:
        kern = cv2.getGaborKernel((15, 15), sigma=3.0, theta=theta, lambd=7.0, gamma=0.6, psi=0.0, ktype=cv2.CV_32F)
        kern -= kern.mean()
        gstack.append(np.abs(cv2.filter2D(L_norm, cv2.CV_32F, kern, borderType=cv2.BORDER_REFLECT_101)))
    gstack_arr = np.stack(gstack, axis=0)
    g_int = gstack_arr[:, border_m:-border_m, border_m:-border_m] if h > 2 * border_m and w > 2 * border_m else gstack_arr
    med_orient = np.median(g_int, axis=(1, 2))
    dom_idx = int(np.argmax(med_orient))
    orth_idx = (dom_idx + 2) % 4
    anisotropy = float(med_orient[dom_idx] / (np.median(med_orient) + 1e-6))

    orth_resp = cv2.GaussianBlur(gstack_arr[orth_idx], (7, 7), 0)
    orth_int = orth_resp[border_m:-border_m, border_m:-border_m] if h > 2 * border_m and w > 2 * border_m else orth_resp
    orth_med = float(np.median(orth_int))
    orth_mad = max(6.0, float(np.median(np.abs(orth_int - orth_med))) * 1.4826)
    orth_z = _zero_border(np.maximum(0.0, (orth_resp - orth_med - 2.6 * orth_mad) / orth_mad), border_m)

    # Coherency disruption cue for strongly directional weaves (e.g. diagonal twill snags)
    coh_cue = np.zeros_like(L_norm)
    if anisotropy > 1.35:
        gx = cv2.Sobel(L_norm, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(L_norm, cv2.CV_32F, 0, 1, ksize=3)
        jxx = cv2.GaussianBlur(gx * gx, (17, 17), 0)
        jyy = cv2.GaussianBlur(gy * gy, (17, 17), 0)
        jxy = cv2.GaussianBlur(gx * gy, (17, 17), 0)
        coh = np.sqrt((jxx - jyy) ** 2 + 4.0 * (jxy ** 2)) / (jxx + jyy + 1e-4)
        coh_int = coh[border_m:-border_m, border_m:-border_m] if h > 2 * border_m and w > 2 * border_m else coh
        coh_med = float(np.median(coh_int))
        coh_mad = max(0.08, float(np.median(np.abs(coh_int - coh_med))) * 1.4826)
        coh_drop = _zero_border(np.maximum(0.0, (coh_med - coh - 1.6 * coh_mad) / coh_mad), border_m)
        coh_cue = coh_drop

    k_bh = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    blackhat = cv2.morphologyEx(L_dewoven, cv2.MORPH_BLACKHAT, k_bh)
    tophat = cv2.morphologyEx(L_dewoven, cv2.MORPH_TOPHAT, k_bh)
    bh_mad = max(3.0, float(np.median(np.abs(blackhat - np.median(blackhat)))) * 1.4826)
    th_mad = max(3.0, float(np.median(np.abs(tophat - np.median(tophat)))) * 1.4826)
    bh_z = _zero_border(np.maximum(0.0, (blackhat - float(np.median(blackhat)) - 3.2 * bh_mad) / bh_mad), 4)
    th_z = _zero_border(np.maximum(0.0, (tophat - float(np.median(tophat)) - 3.2 * th_mad) / th_mad), 4)

    sharp_lum_z = np.maximum(0.0, (dL_raw_abs - max(18.0, 3.5 * L_mad)) / max(5.0, L_mad))
    chroma_z = np.maximum(0.0, (dC - max(6.0, dC_med + 3.6 * dC_mad)) / max(2.2, dC_mad))
    lum_local_z = _zero_border(np.maximum(0.0, (np.abs(dL_local) - max(14.0, 2.5 * dL_local_mad)) / max(5.0, dL_local_mad)), 6)
    tex_z = (np.maximum(0.0, orth_z - 0.8) * 1.1) if anisotropy > 1.25 else np.zeros_like(orth_z)
    coh_modulated = coh_cue * np.minimum(1.8, (0.35 * chroma_z + 0.35 * lum_local_z + 0.30 * tex_z))

    score_map = (
        sharp_lum_z * 1.05
        + chroma_z * 1.15
        + np.maximum(bh_z, th_z) * 0.70
        + lum_local_z * 0.85
        + tex_z * 0.90
        + coh_modulated * 0.90
    )

    strong_mask = (
        (sharp_lum_z >= 2.2)
        | (chroma_z >= 2.8)
        | (score_map >= 3.4)
        | ((tex_z >= 1.2) & ((chroma_z >= 0.8) | (lum_local_z >= 0.7)))
    )

    has_sharp_lum = cv2.dilate((sharp_lum_z >= 2.2).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    weak_sharp = (sharp_lum_z >= 0.25) | (chroma_z >= 0.85) | (np.maximum(bh_z, th_z) >= 1.0)
    k_bridge = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    weak_textured_raw = ((score_map >= 1.35) & (~has_sharp_lum)).astype(np.uint8)
    weak_textured = cv2.morphologyEx(weak_textured_raw, cv2.MORPH_CLOSE, k_bridge, iterations=1) > 0
    weak_mask = weak_sharp | weak_textured

    _, labels_w = cv2.connectedComponents(weak_mask.astype(np.uint8), connectivity=8)
    strong_labels = np.unique(labels_w[strong_mask])
    strong_labels = strong_labels[strong_labels > 0]
    mask = (np.isin(labels_w, strong_labels)).astype(np.uint8) * 255

    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k3, iterations=1)
    mask[:3, :] = 0
    mask[-3:, :] = 0
    mask[:, :3] = 0
    mask[:, -3:] = 0

    num_cc, cc_labels, cc_stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    separated_masks: List[Tuple[int, int, np.ndarray]] = []
    min_area = max(24, int(0.00010 * h * w))
    max_single_area = int(0.45 * h * w)

    for cid in range(1, num_cc):
        area = int(cc_stats[cid, cv2.CC_STAT_AREA])
        if area < min_area or area > max_single_area:
            continue
        x = int(cc_stats[cid, cv2.CC_STAT_LEFT])
        y = int(cc_stats[cid, cv2.CC_STAT_TOP])
        bw = int(cc_stats[cid, cv2.CC_STAT_WIDTH])
        bh = int(cc_stats[cid, cv2.CC_STAT_HEIGHT])
        comp = (cc_labels[y : y + bh, x : x + bw] == cid).astype(np.uint8)
        for sub in _watershed_split_component(comp, min_area):
            separated_masks.append((x, y, sub))

    img_area = float(h * w)
    min_dim = min(h, w)
    detections: List[Dict[str, Any]] = []

    for ox, oy, sub_mask in separated_masks:
        contours, _ = cv2.findContours(sub_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            continue
        cnt = max(contours, key=cv2.contourArea)
        area_px = float(cv2.contourArea(cnt))
        if area_px < min_area:
            continue

        rx, ry, rw, rh = cv2.boundingRect(cnt)
        gx, gy = ox + rx, oy + ry
        perim = float(cv2.arcLength(cnt, True))

        rect = cv2.minAreaRect(cnt)
        rw_rot, rh_rot = rect[1]
        major_ax = max(rw_rot, rh_rot, 1.0)
        minor_ax = max(min(rw_rot, rh_rot), 1.0)
        elongation = major_ax / minor_ax
        hull_area = float(cv2.contourArea(cv2.convexHull(cnt))) + 1e-6
        solidity = area_px / hull_area
        circularity = (4.0 * math.pi * area_px) / max(1e-6, perim ** 2)

        roi_mask = sub_mask[ry : ry + rh, rx : rx + rw] > 0
        dL_roi = dL_raw[gy : gy + rh, gx : gx + rw][roi_mask]
        dL_loc_roi = dL_local[gy : gy + rh, gx : gx + rw][roi_mask]
        mean_dL = float(np.mean(dL_roi))
        mean_dL_loc = float(np.mean(dL_loc_roi))
        core_dL = float(np.percentile(dL_roi, 15))
        mean_dC = float(np.mean(dC[gy : gy + rh, gx : gx + rw][roi_mask]))
        max_dC = float(np.max(dC[gy : gy + rh, gx : gx + rw][roi_mask]))
        mean_tex = float(np.mean(tex_z[gy : gy + rh, gx : gx + rw][roi_mask]))
        max_tex = float(np.max(tex_z[gy : gy + rh, gx : gx + rw][roi_mask]))
        sc_roi = score_map[gy : gy + rh, gx : gx + rw][roi_mask]
        active_sc = sc_roi[sc_roi >= 1.0]
        active_fill = float(len(active_sc)) / max(1, len(sc_roi))
        score_p92 = float(np.percentile(active_sc, 85)) if len(active_sc) > 0 else 0.0
        score_max = float(np.max(sc_roi))

        if score_max < 3.8 or score_p92 < 2.8 or active_fill < 0.28:
            continue

        area_ratio = area_px / img_area
        category = _classify_defect_region(
            mean_dL=mean_dL,
            mean_dL_loc=mean_dL_loc,
            core_dL=core_dL,
            L_mad=L_mad,
            mean_dC=mean_dC,
            max_dC=max_dC,
            dC_med=dC_med,
            dC_mad=dC_mad,
            mean_tex=mean_tex,
            max_tex=max_tex,
            elongation=elongation,
            minor_ax=minor_ax,
            solidity=solidity,
            circularity=circularity,
            area_px=area_px,
            area_ratio=area_ratio,
            min_dim=min_dim,
        )

        # Confidence on 0-100 scale matching DB schema and existing API
        conf = round(min(98.8, max(58.0, 52.0 + 6.0 * min(score_p92, 7.8))), 2)

        global_cnt = cnt + np.array([[[ox, oy]]])
        eps = max(1.0, 0.006 * perim)
        approx = cv2.approxPolyDP(global_cnt, eps, True)
        contour_pts = [[int(p[0][0]), int(p[0][1])] for p in approx]

        M = cv2.moments(global_cnt)
        if M["m00"] > 0:
            cx = int(round(M["m10"] / M["m00"]))
            cy = int(round(M["m01"] / M["m00"]))
        else:
            cx, cy = gx + rw // 2, gy + rh // 2

        detections.append({
            "category": category,
            "confidence": conf,
            "color_hex": DEFECT_COLORS_HEX[category],
            "bbox": {"x": int(gx), "y": int(gy), "w": int(rw), "h": int(rh)},
            "centroid": {"x": cx, "y": cy},
            "area_px": int(round(area_px)),
            "perimeter_px": round(perim, 1),
            "contour": contour_pts,
            "_mean_dL": mean_dL,
            "_score": score_p92 * math.log1p(area_px),
        })

    # Suppress minor rolled-rim bright fragments hugging dark holes
    hole_boxes = [d for d in detections if d["category"] in ("Large Holes", "Small Holes")]
    filtered: List[Dict[str, Any]] = []
    for d in detections:
        if d["category"] not in ("Large Holes", "Small Holes") and d["_mean_dL"] > 5.0:
            cx, cy = d["centroid"]["x"], d["centroid"]["y"]
            is_rim = False
            for hb in hole_boxes:
                b = hb["bbox"]
                if (
                    d["area_px"] < 0.18 * hb["area_px"]
                    and (b["x"] - 14 <= cx <= b["x"] + b["w"] + 14)
                    and (b["y"] - 14 <= cy <= b["y"] + b["h"] + 14)
                ):
                    is_rim = True
                    break
            if is_rim:
                continue
        filtered.append(d)

    filtered.sort(key=lambda d: d["_score"], reverse=True)
    filtered = filtered[:25]
    for d in filtered:
        d.pop("_mean_dL", None)
        d.pop("_score", None)

    return filtered


def _run_demonstration_cv(img_bgr: np.ndarray) -> List[Dict[str, Any]]:
    """Backward-compatible wrapper around pixel-level OpenCV segmentation."""
    return _run_pixel_segmentation_cv(img_bgr)


def _run_yolo_inference(img_bgr: np.ndarray) -> List[Dict[str, Any]]:
    """Run YOLOv8 Instance Segmentation / Detection with pixel mask extraction."""
    h, w = img_bgr.shape[:2]
    results = _yolo_model(
        img_bgr,
        conf=YOLO_CONF_THRESHOLD,
        iou=YOLO_IOU_THRESHOLD,
        imgsz=YOLO_IMGSZ,
        verbose=False,
    )
    detections: List[Dict[str, Any]] = []
    for r in results:
        masks_xy = r.masks.xy if getattr(r, "masks", None) is not None else None
        for idx, box in enumerate(r.boxes):
            x1, y1, x2, y2 = [int(round(v)) for v in box.xyxy[0].tolist()]
            x1 = max(0, min(w - 1, x1))
            y1 = max(0, min(h - 1, y1))
            bw = max(1, min(w - x1, x2 - x1))
            bh = max(1, min(h - y1, y2 - y1))
            cls_id = int(box.cls[0])
            conf = round(float(box.conf[0]) * 100.0, 2)
            raw_label = r.names.get(cls_id, "Surface Damage")
            category = _map_yolo_class(raw_label)

            if masks_xy is not None and idx < len(masks_xy) and len(masks_xy[idx]) >= 3:
                poly = np.round(masks_xy[idx]).astype(np.int32)
                area_px = int(round(float(cv2.contourArea(poly))))
                perim_px = round(float(cv2.arcLength(poly, True)), 1)
                M = cv2.moments(poly)
                if M["m00"] > 0:
                    cx = int(round(M["m10"] / M["m00"]))
                    cy = int(round(M["m01"] / M["m00"]))
                else:
                    cx, cy = x1 + bw // 2, y1 + bh // 2
                contour_pts = [[int(p[0]), int(p[1])] for p in poly]
            else:
                area_px = bw * bh
                perim_px = round(2.0 * (bw + bh), 1)
                cx, cy = x1 + bw // 2, y1 + bh // 2
                contour_pts = [[x1, y1], [x1 + bw, y1], [x1 + bw, y1 + bh], [x1, y1 + bh]]

            detections.append({
                "category": category,
                "confidence": conf,
                "color_hex": DEFECT_COLORS_HEX.get(category, "#F59E0B"),
                "bbox": {"x": x1, "y": y1, "w": bw, "h": bh},
                "centroid": {"x": cx, "y": cy},
                "area_px": max(1, area_px),
                "perimeter_px": perim_px,
                "contour": contour_pts,
            })

    return detections


def render_segmentation_overlay(img_bgr: np.ndarray, detections: List[Dict[str, Any]]) -> np.ndarray:
    """Draw semi-transparent pixel-level defect masks, outer contours, centroids, and edge-safe labels."""
    h, w = img_bgr.shape[:2]
    vis = img_bgr.copy()
    if not detections:
        return vis

    overlay = vis.copy()
    cnt_arrays = []
    for det in detections:
        pts = det.get("contour")
        if pts and len(pts) >= 3:
            cnt_arr = np.array(pts, dtype=np.int32).reshape((-1, 1, 2))
        else:
            b = det["bbox"]
            cnt_arr = np.array([
                [b["x"], b["y"]],
                [b["x"] + b["w"], b["y"]],
                [b["x"] + b["w"], b["y"] + b["h"]],
                [b["x"], b["y"] + b["h"]],
            ], dtype=np.int32).reshape((-1, 1, 2))
        cnt_arrays.append(cnt_arr)
        col = DEFECT_COLORS_BGR.get(det["category"], (60, 145, 232))
        cv2.drawContours(overlay, [cnt_arr], -1, col, thickness=-1)

    vis = cv2.addWeighted(overlay, 0.34, vis, 0.66, 0)

    placed_label_boxes: List[Tuple[int, int, int, int]] = []
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.46 if max(h, w) >= 500 else 0.38

    for idx, (det, cnt_arr) in enumerate(zip(detections, cnt_arrays), start=1):
        col = DEFECT_COLORS_BGR.get(det["category"], (60, 145, 232))
        cv2.drawContours(vis, [cnt_arr], -1, col, thickness=2, lineType=cv2.LINE_AA)

        centroid = det.get("centroid") or {
            "x": det["bbox"]["x"] + det["bbox"]["w"] // 2,
            "y": det["bbox"]["y"] + det["bbox"]["h"] // 2,
        }
        cv2.drawMarker(
            vis,
            (int(centroid["x"]), int(centroid["y"])),
            (255, 255, 255),
            markerType=cv2.MARKER_CROSS,
            markerSize=8,
            thickness=1,
            line_type=cv2.LINE_AA,
        )

        b = det["bbox"]
        label = f"#{idx} {det['category']} {det['confidence']:.0f}%"
        (tw, th), baseline = cv2.getTextSize(label, font, scale, 1)
        pad_x, pad_y = 5, 4
        lw, lh = tw + 2 * pad_x, th + baseline + 2 * pad_y

        lx = max(4, min(int(b["x"]), w - lw - 4))
        ly = int(b["y"]) - lh - 4
        if ly < 4:
            ly = min(h - lh - 4, int(b["y"]) + int(b["h"]) + 4)

        for px1, py1, px2, py2 in placed_label_boxes:
            if not (lx + lw < px1 or lx > px2 or ly + lh < py1 or ly > py2):
                alt_y = py2 + 3
                if alt_y + lh < h - 4:
                    ly = alt_y
                else:
                    ly = max(4, py1 - lh - 3)
        placed_label_boxes.append((lx, ly, lx + lw, ly + lh))

        cv2.rectangle(vis, (lx, ly), (lx + lw, ly + lh), col, -1)
        cv2.rectangle(vis, (lx, ly), (lx + lw, ly + lh), (15, 23, 42), 1)
        lum_bg = 0.114 * col[0] + 0.587 * col[1] + 0.299 * col[2]
        txt_col = (15, 23, 42) if lum_bg > 145 else (255, 255, 255)
        cv2.putText(vis, label, (lx + pad_x, ly + pad_y + th), font, scale, txt_col, 1, cv2.LINE_AA)

    return vis


def _compute_quality_metrics(detections: List[Dict[str, Any]]) -> Tuple[float, str]:
    defect_count = len(detections)
    if defect_count == 0:
        return 98.5, "Pass"
    avg_conf = sum(d["confidence"] for d in detections) / defect_count
    penalty = min(75.0, defect_count * 12.0 + (avg_conf - 60.0) * 0.25)
    quality_score = round(max(15.0, 100.0 - penalty), 2)
    inspection_status = "Fail" if quality_score < 65.0 else "Review"
    return quality_score, inspection_status


def _scale_detections(detections: List[Dict[str, Any]], sx: float, sy: float) -> List[Dict[str, Any]]:
    if sx == 1.0 and sy == 1.0:
        return detections
    scaled: List[Dict[str, Any]] = []
    area_scale = sx * sy
    lin_scale = 0.5 * (sx + sy)
    for d in detections:
        b = d["bbox"]
        c = d["centroid"]
        scaled.append({
            **d,
            "bbox": {
                "x": int(round(b["x"] * sx)),
                "y": int(round(b["y"] * sy)),
                "w": max(1, int(round(b["w"] * sx))),
                "h": max(1, int(round(b["h"] * sy))),
            },
            "centroid": {
                "x": int(round(c["x"] * sx)),
                "y": int(round(c["y"] * sy)),
            },
            "area_px": max(1, int(round(d.get("area_px", 1) * area_scale))),
            "perimeter_px": round(float(d.get("perimeter_px", 0.0)) * lin_scale, 1),
            "contour": [[int(round(pt[0] * sx)), int(round(pt[1] * sy))] for pt in d.get("contour", [])],
        })
    return scaled


def analyze_fabric_array(
    img_bgr: np.ndarray,
    fabric_type: str = "Unspecified",
    max_process_dim: Optional[int] = None,
) -> Dict[str, Any]:
    """Run pixel-level inspection in memory on a decoded BGR image array."""
    t0 = time.perf_counter()
    status_info = get_detector_status()
    orig_h, orig_w = img_bgr.shape[:2]

    work_img = img_bgr
    sx = 1.0
    sy = 1.0
    if max_process_dim and max(orig_h, orig_w) > max_process_dim:
        scale = max_process_dim / float(max(orig_h, orig_w))
        new_w = max(64, int(round(orig_w * scale)))
        new_h = max(64, int(round(orig_h * scale)))
        work_img = cv2.resize(img_bgr, (new_w, new_h), interpolation=cv2.INTER_AREA)
        sx = orig_w / float(new_w)
        sy = orig_h / float(new_h)

    prep = preprocess_fabric_image(work_img)
    if status_info["mode"].startswith("yolo_custom") and _yolo_model is not None:
        detections = _run_yolo_inference(work_img)
    else:
        detections = _run_pixel_segmentation_cv(work_img, prep=prep)

    detections = _scale_detections(detections, sx, sy)
    defect_count = len(detections)
    quality_score, inspection_status = _compute_quality_metrics(detections)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    return {
        "image_width": orig_w,
        "image_height": orig_h,
        "fabric_type": fabric_type,
        "defect_count": defect_count,
        "defects": detections,
        "defect_categories": sorted(list({d["category"] for d in detections})),
        "color_palette": DEFECT_COLORS_HEX,
        "quality_score": quality_score,
        "inspection_status": inspection_status,
        "detection_mode": status_info["mode"],
        "model_version": status_info["model_version"],
        "weights_installed": status_info["weights_installed"],
        "model_note": status_info["note"],
        "processing_ms": elapsed_ms,
        "_prep_bgr": prep["processed_bgr"],
    }


def analyze_fabric_bytes(
    image_bytes: bytes,
    fabric_type: str = "Unspecified",
    max_process_dim: int = 640,
) -> Dict[str, Any]:
    """Fast in-memory defect segmentation for continuous real-time webcam frames."""
    if not image_bytes:
        raise ValueError("Empty image payload.")
    if len(image_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("Image exceeds 10 MB maximum file size.")

    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img_bgr is None:
        raise ValueError("Unable to decode live frame image.")

    result = analyze_fabric_array(img_bgr, fabric_type=fabric_type, max_process_dim=max_process_dim)
    result.pop("_prep_bgr", None)
    return result


def analyze_fabric_image(image_path: Path, fabric_type: str = "Unspecified") -> Dict[str, Any]:
    """
    Run pixel-level defect segmentation on a saved image, write both the
    preprocessed (denoised/CLAHE/sharpened) image and the segmented overlay image,
    and return structured inspection metrics + coordinates.
    """
    img_bgr = cv2.imread(str(image_path))
    if img_bgr is None:
        raise ValueError("Unable to decode image with OpenCV.")

    # Preserve high accuracy while bounding extreme >1600px uploads
    result = analyze_fabric_array(img_bgr, fabric_type=fabric_type, max_process_dim=1440)
    prep_bgr = result.pop("_prep_bgr", None)

    annotated = render_segmentation_overlay(img_bgr, result["defects"])
    processed_name = f"proc_{image_path.stem}.png"
    processed_path = UPLOADS_DIR / processed_name
    cv2.imwrite(str(processed_path), annotated)

    enhanced_name = f"enh_{image_path.stem}.png"
    enhanced_path = UPLOADS_DIR / enhanced_name
    if prep_bgr is not None:
        if prep_bgr.shape[:2] != img_bgr.shape[:2]:
            prep_bgr = cv2.resize(prep_bgr, (img_bgr.shape[1], img_bgr.shape[0]), interpolation=cv2.INTER_CUBIC)
        cv2.imwrite(str(enhanced_path), prep_bgr)
    else:
        cv2.imwrite(str(enhanced_path), img_bgr)

    return {
        "image_filename": image_path.name,
        "processed_image_filename": processed_name,
        "enhanced_image_filename": enhanced_name,
        **result,
    }

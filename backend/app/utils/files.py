import re
import uuid
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from app.core.config import settings

BACKEND_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BACKEND_DIR / "uploads"
OUTPUT_DIR = BACKEND_DIR / "outputs"
IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_TYPES = {".mp4", ".avi", ".mov"}

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


async def read_upload(file: UploadFile, allowed_extensions: set[str]) -> bytes:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in allowed_extensions:
        allowed = ", ".join(sorted(allowed_extensions))
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, f"Unsupported file type. Use: {allowed}.")
    content = await file.read(settings.max_upload_bytes + 1)
    if not content:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The uploaded file is empty.")
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            f"File exceeds the {settings.max_upload_size_mb} MB upload limit.",
        )
    return content


def decode_image(content: bytes) -> np.ndarray:
    try:
        with Image.open(BytesIO(content)) as image:
            image.verify()
        with Image.open(BytesIO(content)) as image:
            rgb_image = image.convert("RGB")
            return cv2.cvtColor(np.array(rgb_image), cv2.COLOR_RGB2BGR)
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The uploaded file is not a valid supported image.") from exc


def save_annotated_image(image: np.ndarray) -> str:
    filename = f"{uuid.uuid4().hex}.jpg"
    output_path = OUTPUT_DIR / filename
    if not cv2.imwrite(str(output_path), image):
        raise RuntimeError("Could not save the annotated image.")
    return filename


def save_depth_visualization(depth_map: np.ndarray) -> str:
    finite_depth = depth_map[np.isfinite(depth_map)]
    if finite_depth.size == 0:
        raise ValueError("The depth map contains no finite values.")
    lower, upper = np.percentile(finite_depth, [2, 98])
    if upper <= lower:
        raise ValueError("The depth map has no usable range to visualize.")
    safe_depth = np.nan_to_num(depth_map, nan=lower, posinf=upper, neginf=lower)
    normalized = np.clip((safe_depth - lower) / (upper - lower), 0, 1)
    grayscale = (normalized * 255).astype(np.uint8)
    visualization = cv2.applyColorMap(grayscale, cv2.COLORMAP_TURBO)
    filename = f"{uuid.uuid4().hex}.png"
    output_path = OUTPUT_DIR / filename
    if not cv2.imwrite(str(output_path), visualization):
        raise RuntimeError("Could not save the depth visualization.")
    return filename


def safe_result_path(filename: str) -> Path:
    if not re.fullmatch(r"[a-f0-9]{32}\.jpg", filename):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Result not found.")
    result_path = (OUTPUT_DIR / filename).resolve()
    if result_path.parent != OUTPUT_DIR.resolve() or not result_path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Result not found.")
    return result_path


def safe_depth_map_path(filename: str) -> Path:
    if not re.fullmatch(r"[a-f0-9]{32}\.png", filename):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Depth map not found.")
    result_path = (OUTPUT_DIR / filename).resolve()
    if result_path.parent != OUTPUT_DIR.resolve() or not result_path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Depth map not found.")
    return result_path

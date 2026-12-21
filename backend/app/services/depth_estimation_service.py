import logging
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
import shutil

import numpy as np

from app.core.config import settings
from app.models.schemas import Detection
from app.utils.files import BACKEND_DIR

logger = logging.getLogger(__name__)

MODEL_CONFIGS: dict[str, dict[str, Any]] = {
    "vits": {"features": 64, "out_channels": [48, 96, 192, 384], "size": "Small"},
    "vitb": {"features": 128, "out_channels": [96, 192, 384, 768], "size": "Base"},
    "vitl": {"features": 256, "out_channels": [256, 512, 1024, 1024], "size": "Large"},
}
DATASET_NAMES = {"indoor": ("hypersim", "Hypersim"), "outdoor": ("vkitti", "VKITTI")}
MODEL_CODE_PATH = BACKEND_DIR / "vendor" / "Depth-Anything-V2" / "metric_depth"
WEIGHTS_DIR = BACKEND_DIR / "models" / "depth_anything_v2"


class DepthEstimationService:
    def __init__(self) -> None:
        self._model: Any | None = None
        self._torch: Any | None = None
        self._device: str | None = None
        self._error: str | None = None
        self._lock = threading.RLock()

    @property
    def ready(self) -> bool:
        return self._model is not None

    @property
    def error(self) -> str | None:
        return self._error

    @property
    def device(self) -> str | None:
        return self._device

    @property
    def model_name(self) -> str:
        return f"Depth Anything V2 Metric ({settings.depth_dataset}, {settings.depth_encoder})"

    def load(self) -> None:
        with self._lock:
            if self._model is not None:
                return
            try:
                if settings.depth_dataset not in DATASET_NAMES:
                    raise ValueError("DEPTH_DATASET must be 'indoor' or 'outdoor'.")
                if settings.depth_encoder not in MODEL_CONFIGS:
                    raise ValueError("DEPTH_ENCODER must be 'vits', 'vitb', or 'vitl'.")
                if not 224 <= settings.depth_input_size <= 1022:
                    raise ValueError("DEPTH_INPUT_SIZE must be between 224 and 1022.")
                if not MODEL_CODE_PATH.is_dir():
                    raise RuntimeError(
                        "Official Depth Anything V2 source is missing. Run "
                        "'git submodule update --init --recursive' from the repository root."
                    )

                import torch

                torch.set_num_threads(settings.inference_cpu_threads)
                sys.path.insert(0, str(MODEL_CODE_PATH))
                from depth_anything_v2.dpt import DepthAnythingV2

                dataset, dataset_title = DATASET_NAMES[settings.depth_dataset]
                encoder_config = MODEL_CONFIGS[settings.depth_encoder]
                max_depth = settings.depth_max_distance_meters
                weights_path = WEIGHTS_DIR / f"depth_anything_v2_metric_{dataset}_{settings.depth_encoder}.pth"
                weights_url = (
                    "https://huggingface.co/depth-anything/"
                    f"Depth-Anything-V2-Metric-{dataset_title}-{encoder_config['size']}"
                    f"/resolve/main/{weights_path.name}"
                )
                self._download_weights(weights_path, weights_url)

                model = DepthAnythingV2(
                    encoder=settings.depth_encoder,
                    features=encoder_config["features"],
                    out_channels=encoder_config["out_channels"],
                    max_depth=max_depth,
                )
                state_dict = torch.load(weights_path, map_location="cpu", weights_only=True)
                model.load_state_dict(state_dict, strict=True)

                if torch.cuda.is_available():
                    device = "cuda"
                elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                    device = "mps"
                else:
                    device = "cpu"
                self._model = model.to(device).eval()
                self._torch = torch
                self._device = device
                self._error = None
                logger.info("Loaded %s from %s on %s.", self.model_name, weights_path, device)
            except Exception as exc:
                self._error = f"Could not load {self.model_name}: {exc}"
                logger.exception("Depth Anything V2 Metric initialization failed.")
                raise RuntimeError(self._error) from exc

    @staticmethod
    def _download_weights(path: Path, url: str) -> None:
        if path.is_file() and path.stat().st_size > 0:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = path.with_suffix(path.suffix + ".part")
        try:
            logger.info("Downloading official metric-depth checkpoint to %s.", path)
            with urllib.request.urlopen(url, timeout=60) as response, temporary_path.open("wb") as target:
                shutil.copyfileobj(response, target)
            if not temporary_path.is_file() or temporary_path.stat().st_size == 0:
                raise RuntimeError("The checkpoint download was empty.")
            temporary_path.replace(path)
        except (OSError, urllib.error.URLError, RuntimeError) as exc:
            temporary_path.unlink(missing_ok=True)
            raise RuntimeError(f"Could not download metric-depth weights from {url}: {exc}") from exc

    def estimate(
        self, image_bgr: np.ndarray, detections: list[Detection]
    ) -> tuple[np.ndarray, list[Detection]]:
        if self._model is None or self._torch is None:
            raise RuntimeError(self._error or "The metric depth model is not loaded.")
        if image_bgr.ndim != 3 or image_bgr.shape[2] != 3:
            raise ValueError("Depth estimation requires a three-channel BGR image.")

        with self._lock, self._torch.inference_mode():
            depth_map = self._model.infer_image(image_bgr, settings.depth_input_size)
        if depth_map.shape != image_bgr.shape[:2]:
            raise RuntimeError("The metric depth model returned an unexpected map size.")
        if not np.isfinite(depth_map).any():
            raise RuntimeError("The metric depth model returned no finite values.")
        valid = np.isfinite(depth_map) & (depth_map >= 0.1) & (
            depth_map <= settings.depth_max_distance_meters
        )
        if not valid.any():
            raise RuntimeError("The metric depth model returned no values within its documented range.")

        return depth_map, add_object_distances(depth_map, detections, settings.depth_max_distance_meters)


def add_object_distances(
    depth_map: np.ndarray, detections: list[Detection], max_depth_meters: float
) -> list[Detection]:
    height, width = depth_map.shape[:2]
    enriched: list[Detection] = []
    for detection in detections:
        x1, y1, x2, y2 = detection.bbox
        left = max(0, min(width, int(np.floor(x1))))
        top = max(0, min(height, int(np.floor(y1))))
        right = max(0, min(width, int(np.ceil(x2))))
        bottom = max(0, min(height, int(np.ceil(y2))))
        box_width, box_height = right - left, bottom - top
        if box_width < 1 or box_height < 1:
            enriched.append(_unavailable(detection))
            continue

        inset_x, inset_y = int(box_width * 0.1), int(box_height * 0.1)
        if box_width - 2 * inset_x >= 3 and box_height - 2 * inset_y >= 3:
            left, right = left + inset_x, right - inset_x
            top, bottom = top + inset_y, bottom - inset_y
        region = depth_map[top:bottom, left:right]
        valid = np.isfinite(region) & (region >= 0.1) & (region <= max_depth_meters)
        values = region[valid]
        if values.size < 9 or values.size / region.size < 0.5:
            enriched.append(_unavailable(detection))
            continue

        median = float(np.median(values))
        median_deviation = float(np.median(np.abs(values - median)))
        if median <= 0 or median_deviation / median > 0.35:
            enriched.append(_unavailable(detection))
            continue
        enriched.append(
            detection.model_copy(
                update={
                    "distance_meters": round(median, 2),
                    "distance_status": "estimated",
                }
            )
        )
    return enriched


def _unavailable(detection: Detection) -> Detection:
    return detection.model_copy(update={"distance_meters": None, "distance_status": "unavailable"})


depth_estimator = DepthEstimationService()

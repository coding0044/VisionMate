import threading

import cv2
import numpy as np
from ultralytics import YOLO

from app.core.config import settings
from app.models.schemas import Detection, ObjectCount



class Detector:
    def __init__(self) -> None:
        self._model: YOLO | None = None
        self._error: str | None = None
        self._lock = threading.Lock()

    @property
    def ready(self) -> bool:
        return self._model is not None

    @property
    def error(self) -> str | None:
        return self._error

    def load(self) -> None:
        with self._lock:
            if self._model is not None:
                return
            try:
                import torch

                torch.set_num_threads(settings.inference_cpu_threads)
                cv2.setNumThreads(1)
                self._model = YOLO(settings.model_name)
                self._error = None
            except Exception as exc:
                self._error = f"Could not load {settings.model_name}: {exc}"
                raise RuntimeError(self._error) from exc

    def detect(self, image: np.ndarray) -> tuple[list[Detection], np.ndarray]:
        if self._model is None:
            raise RuntimeError(self._error or "The YOLO model is not loaded.")

        with self._lock:
            result = self._model.predict(
                source=image,
                conf=settings.confidence_threshold,
                verbose=False,
            )[0]
        detections: list[Detection] = []
        if result.boxes is not None:
            for box in result.boxes:
                class_id = int(box.cls.item())
                x1, y1, x2, y2 = (float(value) for value in box.xyxy[0].tolist())
                detections.append(
                    Detection(
                        class_name=result.names[class_id],
                        confidence=float(box.conf.item()),
                        bbox=[x1, y1, x2, y2],
                        position=horizontal_position((x1 + x2) / 2, image.shape[1]),
                    )
                )
        return detections, result.plot()


def horizontal_position(center_x: float, image_width: int) -> str:
    relative_x = center_x / image_width
    if relative_x < 1 / 3:
        return "Left"
    if relative_x > 2 / 3:
        return "Right"
    return "Center"


def aggregate_objects(detections: list[Detection]) -> list[ObjectCount]:
    grouped: dict[str, list[Detection]] = {}
    for detection in detections:
        grouped.setdefault(detection.class_name, []).append(detection)

    return [
        ObjectCount(
            class_name=class_name,
            count=len(items),
            average_confidence=sum(item.confidence for item in items) / len(items),
            position=max(
                ("Left", "Center", "Right"),
                key=lambda position: sum(item.position == position for item in items),
            ),
        )
        for class_name, items in sorted(grouped.items())
    ]


def make_summary(objects: list[ObjectCount]) -> str:
    if not objects:
        return "No supported objects were detected."
    descriptions = [
        f"{item.count} {item.class_name}{'' if item.count == 1 else 's'} ({item.position.lower()})"
        for item in objects
    ]
    return "Detected " + ", ".join(descriptions) + "."


detector = Detector()

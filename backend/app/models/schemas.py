from pydantic import BaseModel


class Detection(BaseModel):
    class_name: str
    confidence: float
    bbox: list[float]
    position: str


class ObjectCount(BaseModel):
    class_name: str
    count: int
    average_confidence: float
    position: str


class ImageAnalysisResponse(BaseModel):
    media_type: str = "image"
    filename: str
    width: int
    height: int
    detection_count: int
    detections: list[Detection]
    objects: list[ObjectCount]
    summary: str
    annotated_image_url: str


class VideoFrame(BaseModel):
    timestamp_seconds: float
    detections: list[Detection]


class VideoAnalysisResponse(BaseModel):
    media_type: str = "video"
    filename: str
    duration_seconds: float
    analyzed_frames: int
    detection_count: int
    objects: list[ObjectCount]
    frames: list[VideoFrame]
    summary: str
    annotated_image_url: str | None


class HealthResponse(BaseModel):
    status: str
    model_ready: bool


class ModelHealthResponse(BaseModel):
    ready: bool
    model_name: str
    error: str | None = None

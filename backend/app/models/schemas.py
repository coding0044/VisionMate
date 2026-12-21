from typing import Literal

from pydantic import BaseModel, Field


class Detection(BaseModel):
    class_name: str
    confidence: float
    bbox: list[float]
    position: str
    distance_meters: float | None = None
    distance_status: Literal["estimated", "unavailable"] = "unavailable"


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
    depth_map_url: str | None = None
    depth_status: Literal["ready", "unavailable"] = "unavailable"


class VideoFrame(BaseModel):
    timestamp_seconds: float
    detections: list[Detection]


class VideoDistanceSummary(BaseModel):
    class_name: str
    observations: int
    first_timestamp_seconds: float
    first_distance_meters: float
    last_timestamp_seconds: float
    last_distance_meters: float
    change_meters: float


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
    depth_map_url: str | None = None
    depth_status: Literal["ready", "unavailable"] = "unavailable"
    distance_summaries: list[VideoDistanceSummary] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str
    model_ready: bool


class ModelHealthResponse(BaseModel):
    ready: bool
    model_name: str
    error: str | None = None


class DepthModelHealthResponse(BaseModel):
    ready: bool
    model_name: str
    dataset: Literal["indoor", "outdoor"]
    encoder: str
    device: str | None = None
    error: str | None = None

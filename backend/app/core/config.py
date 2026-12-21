from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "VisionMate API"
    model_name: str = "yolov8n.pt"
    depth_dataset: Literal["indoor", "outdoor"] = "indoor"
    depth_encoder: Literal["vits", "vitb", "vitl"] = "vits"
    depth_input_size: int = 518
    inference_cpu_threads: int = Field(default=4, ge=1)
    max_upload_size_mb: int = 25
    video_sample_interval_seconds: float = 1.0
    max_video_frames: int = 16
    confidence_threshold: float = 0.25
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def depth_max_distance_meters(self) -> float:
        return 20.0 if self.depth_dataset == "indoor" else 80.0


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

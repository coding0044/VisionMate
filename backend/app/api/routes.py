import logging
import tempfile
from pathlib import Path

import cv2
from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

from app.core.config import settings
from app.models.schemas import (
    HealthResponse,
    ImageAnalysisResponse,
    ModelHealthResponse,
    VideoAnalysisResponse,
    VideoFrame,
)
from app.services.detector import aggregate_objects, detector, make_summary
from app.utils.files import (
    IMAGE_TYPES,
    VIDEO_TYPES,
    decode_image,
    read_upload,
    safe_result_path,
    save_annotated_image,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", model_ready=detector.ready)


@router.get("/health/model", response_model=ModelHealthResponse)
async def model_health() -> ModelHealthResponse:
    return ModelHealthResponse(ready=detector.ready, model_name=settings.model_name, error=detector.error)


@router.post("/api/v1/analyze/image", response_model=ImageAnalysisResponse)
async def analyze_image(file: UploadFile = File(...)) -> ImageAnalysisResponse:
    content = await read_upload(file, IMAGE_TYPES)
    image = decode_image(content)
    try:
        detections, annotated = await run_in_threadpool(detector.detect, image)
        output_filename = await run_in_threadpool(save_annotated_image, annotated)
    except Exception as exc:
        logger.exception("Image analysis failed")
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Image analysis failed. Check that the YOLO model is available and try again.",
        ) from exc

    objects = aggregate_objects(detections)
    return ImageAnalysisResponse(
        filename=file.filename or "image",
        width=int(image.shape[1]),
        height=int(image.shape[0]),
        detection_count=len(detections),
        detections=detections,
        objects=objects,
        summary=make_summary(objects),
        annotated_image_url=f"/api/v1/results/{output_filename}",
    )


@router.post("/api/v1/analyze/video", response_model=VideoAnalysisResponse)
async def analyze_video(file: UploadFile = File(...)) -> VideoAnalysisResponse:
    content = await read_upload(file, VIDEO_TYPES)
    suffix = Path(file.filename or "upload.mp4").suffix.lower()
    temp_path: Path | None = None
    capture: cv2.VideoCapture | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temp_file:
            temp_file.write(content)
            temp_path = Path(temp_file.name)

        capture = cv2.VideoCapture(str(temp_path))
        if not capture.isOpened():
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                "Could not decode this video. Check that it is valid and uses a supported codec.",
            )

        fps = capture.get(cv2.CAP_PROP_FPS)
        frame_count = capture.get(cv2.CAP_PROP_FRAME_COUNT)
        if fps <= 0 or frame_count <= 0:
            capture.release()
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                "The video has invalid duration or frame-rate metadata.",
            )

        duration = frame_count / fps
        step = max(1, round(fps * settings.video_sample_interval_seconds))
        frames: list[VideoFrame] = []
        all_detections = []
        last_annotated = None
        frame_index = 0
        while len(frames) < settings.max_video_frames:
            success, frame = capture.read()
            if not success:
                break
            if frame_index % step == 0:
                detections, annotated = await run_in_threadpool(detector.detect, frame)
                timestamp = frame_index / fps
                frames.append(VideoFrame(timestamp_seconds=round(timestamp, 2), detections=detections))
                all_detections.extend(detections)
                last_annotated = annotated
            frame_index += 1
        capture.release()

        if not frames:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "No video frames could be read.")
        annotated_filename = await run_in_threadpool(save_annotated_image, last_annotated)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Video analysis failed")
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Video analysis failed. Check that the YOLO model is available and try again.",
        ) from exc
    finally:
        if capture is not None:
            capture.release()
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)

    objects = aggregate_objects(all_detections)
    if objects:
        object_summary = ", ".join(
            f"{item.count} {item.class_name}{'' if item.count == 1 else 's'} across sampled frames"
            for item in objects
        )
        summary = f"Analyzed {len(frames)} frames over {duration:.1f} seconds. Detected {object_summary}."
    else:
        summary = f"Analyzed {len(frames)} frames over {duration:.1f} seconds. No supported objects were detected."

    return VideoAnalysisResponse(
        filename=file.filename or "video",
        duration_seconds=round(duration, 2),
        analyzed_frames=len(frames),
        detection_count=len(all_detections),
        objects=objects,
        frames=frames,
        summary=summary,
        annotated_image_url=f"/api/v1/results/{annotated_filename}" if annotated_filename else None,
    )


@router.get("/api/v1/results/{filename}")
async def get_result(filename: str) -> FileResponse:
    result_path = safe_result_path(filename)
    return FileResponse(result_path, media_type="image/jpeg", content_disposition_type="inline")

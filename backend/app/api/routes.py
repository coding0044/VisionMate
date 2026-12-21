import logging
import math
import tempfile
from pathlib import Path

import cv2
import numpy as np
from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

from app.core.config import settings
from app.models.schemas import (
    HealthResponse,
    DepthModelHealthResponse,
    ImageAnalysisResponse,
    ModelHealthResponse,
    VideoDistanceSummary,
    VideoAnalysisResponse,
    VideoFrame,
)
from app.services.detector import aggregate_objects, detector, make_summary
from app.services.depth_estimation_service import depth_estimator
from app.utils.files import (
    IMAGE_TYPES,
    VIDEO_TYPES,
    decode_image,
    read_upload,
    safe_depth_map_path,
    safe_result_path,
    save_annotated_image,
    save_depth_visualization,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", model_ready=detector.ready)


@router.get("/health/model", response_model=ModelHealthResponse)
async def model_health() -> ModelHealthResponse:
    return ModelHealthResponse(ready=detector.ready, model_name=settings.model_name, error=detector.error)


@router.get("/health/depth", response_model=DepthModelHealthResponse)
async def depth_model_health() -> DepthModelHealthResponse:
    return DepthModelHealthResponse(
        ready=depth_estimator.ready,
        model_name=depth_estimator.model_name,
        dataset=settings.depth_dataset,
        encoder=settings.depth_encoder,
        device=depth_estimator.device,
        error=depth_estimator.error,
    )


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

    depth_filename: str | None = None
    depth_status = "unavailable"
    if depth_estimator.ready:
        try:
            depth_map, detections = await run_in_threadpool(depth_estimator.estimate, image, detections)
            depth_status = "ready"
        except Exception:
            logger.exception("Metric depth estimation failed for image %s.", file.filename or "image")
        else:
            try:
                depth_filename = await run_in_threadpool(save_depth_visualization, depth_map)
            except Exception:
                logger.exception("Could not save depth visualization for image %s.", file.filename or "image")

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
        depth_map_url=f"/api/v1/depth-maps/{depth_filename}" if depth_filename else None,
        depth_status=depth_status,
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

        frame_count = int(frame_count)
        duration = frame_count / fps
        sample_indices = select_video_frame_indices(
            frame_count,
            fps,
            settings.video_sample_interval_seconds,
            settings.max_video_frames,
        )
        frames: list[VideoFrame] = []
        all_detections = []
        last_annotated = None
        last_depth_map = None
        depth_succeeded = False
        for frame_index in sample_indices:
            capture.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
            success, frame = capture.read()
            if not success:
                logger.warning("Could not read sampled video frame %s.", frame_index)
                continue
            detections, annotated = await run_in_threadpool(detector.detect, frame)
            timestamp = frame_index / fps
            if depth_estimator.ready:
                try:
                    last_depth_map, detections = await run_in_threadpool(
                        depth_estimator.estimate, frame, detections
                    )
                    depth_succeeded = True
                except Exception:
                    logger.exception("Metric depth estimation failed for video frame at %.2fs.", timestamp)
            frames.append(VideoFrame(timestamp_seconds=round(timestamp, 2), detections=detections))
            all_detections.extend(detections)
            last_annotated = annotated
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

    depth_filename = None
    if last_depth_map is not None:
        try:
            depth_filename = await run_in_threadpool(save_depth_visualization, last_depth_map)
        except Exception:
            logger.exception("Could not save the video depth visualization.")

    objects = aggregate_objects(all_detections)
    if objects:
        object_summary = ", ".join(
            f"{item.count} {item.class_name} detection{'' if item.count == 1 else 's'} across sampled frames"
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
        depth_map_url=f"/api/v1/depth-maps/{depth_filename}" if depth_filename else None,
        depth_status="ready" if depth_succeeded else "unavailable",
        distance_summaries=summarize_video_distances(frames),
    )


def select_video_frame_indices(
    frame_count: int,
    fps: float,
    sample_interval_seconds: float,
    max_frames: int,
) -> list[int]:
    if frame_count <= 0 or fps <= 0 or sample_interval_seconds <= 0 or max_frames <= 0:
        return []
    interval_samples = math.ceil((frame_count - 1) / (fps * sample_interval_seconds)) + 1
    sample_count = min(frame_count, max_frames, interval_samples)
    if sample_count == 1:
        return [0]
    return [
        round(index * (frame_count - 1) / (sample_count - 1))
        for index in range(sample_count)
    ]


def summarize_video_distances(frames: list[VideoFrame]) -> list[VideoDistanceSummary]:
    observations: dict[str, list[tuple[float, float]]] = {}
    for frame in frames:
        by_class: dict[str, list[float]] = {}
        for detection in frame.detections:
            if detection.distance_status == "estimated" and detection.distance_meters is not None:
                by_class.setdefault(detection.class_name, []).append(detection.distance_meters)
        for class_name, distances in by_class.items():
            observations.setdefault(class_name, []).append(
                (frame.timestamp_seconds, float(np.median(distances)))
            )
    return [
        VideoDistanceSummary(
            class_name=class_name,
            observations=len(values),
            first_timestamp_seconds=values[0][0],
            first_distance_meters=values[0][1],
            last_timestamp_seconds=values[-1][0],
            last_distance_meters=values[-1][1],
            change_meters=round(values[-1][1] - values[0][1], 2),
        )
        for class_name, values in sorted(observations.items())
        if len(values) >= 2
    ]


@router.get("/api/v1/results/{filename}")
async def get_result(filename: str) -> FileResponse:
    result_path = safe_result_path(filename)
    return FileResponse(result_path, media_type="image/jpeg", content_disposition_type="inline")


@router.get("/api/v1/depth-maps/{filename}")
async def get_depth_map(filename: str) -> FileResponse:
    depth_path = safe_depth_map_path(filename)
    return FileResponse(depth_path, media_type="image/png", content_disposition_type="inline")

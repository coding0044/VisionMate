import numpy as np

from app.models.schemas import Detection
from app.models.schemas import VideoFrame
from app.api.routes import summarize_video_distances
from app.services.detector import aggregate_objects, horizontal_position, make_summary
from app.services.depth_estimation_service import add_object_distances


def test_horizontal_position_uses_image_relative_thirds() -> None:
    assert horizontal_position(20, 100) == "Left"
    assert horizontal_position(50, 100) == "Center"
    assert horizontal_position(80, 100) == "Right"


def test_aggregate_objects_counts_and_averages_detections() -> None:
    detections = [
        Detection(class_name="person", confidence=0.8, bbox=[0, 0, 10, 10], position="Left"),
        Detection(class_name="person", confidence=0.6, bbox=[0, 0, 10, 10], position="Left"),
        Detection(class_name="chair", confidence=0.9, bbox=[0, 0, 10, 10], position="Right"),
    ]

    objects = aggregate_objects(detections)

    assert [(item.class_name, item.count, item.position) for item in objects] == [
        ("chair", 1, "Right"),
        ("person", 2, "Left"),
    ]
    assert objects[1].average_confidence == 0.7


def test_empty_summary_does_not_claim_detections() -> None:
    assert make_summary([]) == "No supported objects were detected."


def test_object_distance_uses_bbox_median_and_ignores_outliers() -> None:
    depth_map = np.full((8, 8), 2.4, dtype=np.float32)
    depth_map[0, 0] = 18.0
    depth_map[1, 1] = np.nan
    detection = Detection(
        class_name="chair",
        confidence=0.9,
        bbox=[0, 0, 8, 8],
        position="Center",
    )

    enriched = add_object_distances(depth_map, [detection], max_depth_meters=20)

    assert enriched[0].distance_status == "estimated"
    assert enriched[0].distance_meters == 2.4


def test_object_distance_is_unavailable_for_unreliable_depth_region() -> None:
    depth_map = np.full((8, 8), 2.0, dtype=np.float32)
    depth_map[:, 4:] = 10.0
    detection = Detection(
        class_name="person",
        confidence=0.9,
        bbox=[0, 0, 8, 8],
        position="Center",
    )

    enriched = add_object_distances(depth_map, [detection], max_depth_meters=20)

    assert enriched[0].distance_status == "unavailable"
    assert enriched[0].distance_meters is None


def test_video_distance_summary_uses_frame_medians_and_timestamps() -> None:
    first = Detection(
        class_name="person",
        confidence=0.9,
        bbox=[0, 0, 10, 10],
        position="Center",
        distance_meters=2.0,
        distance_status="estimated",
    )
    second = first.model_copy(update={"distance_meters": 4.0})
    last = first.model_copy(update={"distance_meters": 3.0})

    summaries = summarize_video_distances(
        [
            VideoFrame(timestamp_seconds=1.0, detections=[first, second]),
            VideoFrame(timestamp_seconds=2.0, detections=[last]),
        ]
    )

    assert len(summaries) == 1
    assert summaries[0].observations == 2
    assert summaries[0].first_distance_meters == 3.0
    assert summaries[0].last_distance_meters == 3.0
    assert summaries[0].change_meters == 0.0

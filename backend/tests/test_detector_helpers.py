from app.models.schemas import Detection
from app.services.detector import aggregate_objects, horizontal_position, make_summary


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

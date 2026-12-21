from app.api.routes import select_video_frame_indices


def test_video_sampling_is_bounded_and_spans_the_full_clip() -> None:
    indices = select_video_frame_indices(
        frame_count=12_000,
        fps=30,
        sample_interval_seconds=1,
        max_frames=16,
    )

    assert len(indices) == 16
    assert indices[0] == 0
    assert indices[-1] == 11_999
    assert indices == sorted(set(indices))


def test_video_sampling_preserves_interval_on_short_clip() -> None:
    assert select_video_frame_indices(6, 5, 1, 16) == [0, 5]


def test_video_sampling_returns_empty_for_invalid_metadata() -> None:
    assert select_video_frame_indices(0, 30, 1, 16) == []
    assert select_video_frame_indices(30, 0, 1, 16) == []
    assert select_video_frame_indices(30, 30, 1, 0) == []

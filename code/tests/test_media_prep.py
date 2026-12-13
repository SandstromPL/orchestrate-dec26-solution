"""Characterization tests for tools/media_prep.py (written before the plan; see ledger ruling)."""

import config
from tools.media_prep import catalog_is_complete, check_description, frame_times, referenced_media


def test_committed_catalog_is_complete():
    assert catalog_is_complete()


def test_referenced_media_splits_multi_file_paths():
    media = referenced_media(config.DATASET_DIR)
    assert len(media) == 88  # 60 jpg + 28 mp4 on disk
    carousel = "media/chagee/tiramisu-teas-1-1714832280077078-02.jpg"
    assert "ad_101" in media[carousel]
    assert all("\n" not in path for path in media)


def test_frame_times_keeps_every_segment_midpoint():
    times = frame_times(10.0, {(0, 3000), (3000, 4000), (4000, 7800)})
    for midpoint in (1.5, 3.5, 5.9):
        assert midpoint in times


def test_frame_times_spacing_and_bounds():
    times = frame_times(54.0, {(0, 3000)})
    assert times == sorted(times)
    assert len(times) <= 40
    assert all(0 <= t <= 54.0 for t in times)
    gaps = [b - a for a, b in zip(times, times[1:])]
    assert min(gaps) >= 0.4


def test_check_description_flags_frame_count_mismatch():
    desc = {"summary": "s", "frames": [{"t": 0.5}], "scene_changes_at": [],
            "captions_or_sound_labels": [], "notable_details": []}
    assert check_description("video", desc, [0.5]) == []
    problems = check_description("video", desc, [0.5, 2.5])
    assert problems and "expected 2" in problems[0]


def test_check_description_flags_missing_image_keys():
    problems = check_description("image", {"summary": "s"}, None)
    assert problems and "missing keys" in problems[0]

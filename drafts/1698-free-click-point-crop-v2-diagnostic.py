"""Tracking-only prototype for screenshot-space free-click crop selection.

Does not create session templates, issue clicks, or change the locator API.
The proposed 24-pixel radius and 8-pixel minimum half-size need review.
"""
import math

import cv2
import numpy as np
import pytest


def point_crop(frame, point, *, secret=False):
    """Return a centered, half-open pixel box and in-memory crop, or None."""
    if secret or frame is None or frame.ndim != 3 or frame.shape[2] != 3 or frame.dtype != np.uint8:
        return None
    if not all(math.isfinite(value) for value in point):
        return None
    height, width = frame.shape[:2]
    x, y = point
    if not (0 <= x < width and 0 <= y < height):
        return None
    x, y = math.floor(x), math.floor(y)
    # TemplateMatch returns x + width // 2, y + height // 2.
    # Shrink symmetrically rather than shifting the user's requested point.
    rx, ry = min(24, x, width - x), min(24, y, height - y)
    if min(rx, ry) < 8:
        return None
    box = (x - rx, y - ry, x + rx, y + ry)
    crop = frame[box[1]:box[3], box[0]:box[2]]
    # The matcher converts BGR templates to grayscale before correlation.
    if not crop.size or not np.ptp(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)):
        return None
    return box, crop.copy()


@pytest.fixture
def frame():
    return np.random.default_rng(1698).integers(0, 256, (100, 120, 3), dtype=np.uint8)


@pytest.mark.parametrize("point,expected", [
    ((60, 50), (36, 26, 84, 74)),
    ((60.9, 50.9), (36, 26, 84, 74)),
    ((10, 50), (0, 26, 20, 74)),
    ((110, 50), (100, 26, 120, 74)),
    ((60, 10), (36, 0, 84, 20)),
    ((60, 90), (36, 80, 84, 100)),
    ((8, 8), (0, 0, 16, 16)),
    ((112, 92), (104, 84, 120, 100)),
])
def test_crop_preserves_requested_template_center(frame, point, expected):
    box, crop = point_crop(frame, point)
    assert box == expected
    x1, y1, x2, y2 = box
    np.testing.assert_array_equal(crop, frame[y1:y2, x1:x2])
    assert not np.shares_memory(crop, frame)
    scores = cv2.matchTemplate(frame, crop, cv2.TM_CCOEFF_NORMED)
    _, score, _, (left, top) = cv2.minMaxLoc(scores)
    assert score > 0.999
    assert (left + crop.shape[1] // 2, top + crop.shape[0] // 2) == tuple(map(math.floor, point))


@pytest.mark.parametrize("point", [
    (-1, 50), (120, 50), (60, -1), (60, 100),
    (float("nan"), 50), (60, float("inf")), (float("-inf"), 50),
    (0, 50), (7, 50), (113, 50), (60, 7), (60, 93),
])
def test_invalid_or_too_near_edge_points_are_refused(frame, point):
    assert point_crop(frame, point) is None


@pytest.mark.parametrize("frame", [None, np.zeros((0, 0, 3), dtype=np.uint8),
    np.zeros((100, 120), dtype=np.uint8), np.full((100, 120, 3), [20, 80, 200], dtype=np.uint8)])
def test_missing_or_constant_frame_is_refused(frame):
    assert point_crop(frame, (60, 50)) is None


def test_secret_refusal_precedes_frame_access():
    # object() has no frame attributes: accessing pixels or shape would fail.
    assert point_crop(object(), (60, 50), secret=True) is None


def test_relocated_template_preserves_relative_replay_point(frame):
    box, crop = point_crop(frame, (60, 50))
    moved = np.zeros((140, 160, 3), dtype=np.uint8)
    moved[70:118, 80:128] = crop
    scores = cv2.matchTemplate(moved, crop, cv2.TM_CCOEFF_NORMED)
    _, score, _, (x, y) = cv2.minMaxLoc(scores)
    assert score > 0.999
    assert (x + crop.shape[1] // 2, y + crop.shape[0] // 2) == (104, 94)
    assert box == (36, 26, 84, 74)


@pytest.mark.parametrize("point", [(60, 50), (60.9, 50.9), (10, 50), (110, 50),
    (60, 10), (60, 90), (8, 8), (112, 92)])
def test_engine_fast_path_returns_selected_center(frame, point):
    from engine_excerpt import EngineExcerpt

    box, crop = point_crop(frame, point)
    matched = EngineExcerpt()._match_template_fast(frame, crop, 0.85, 0)
    assert matched == (True, tuple(map(math.floor, point)), (box[:2], box[2:]))


@pytest.mark.parametrize("colors", [([0, 0, 100], [0, 51, 0]), ([0, 0, 200], [0, 102, 0])])
def test_rejects_color_variation_invisible_to_engine(colors):
    frame = np.empty((100, 120, 3), dtype=np.uint8)
    frame[:, :60], frame[:, 60:] = colors
    assert np.ptp(frame, axis=(0, 1)).any()
    assert np.ptp(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)) == 0
    assert point_crop(frame, (60, 50)) is None


@pytest.mark.parametrize("shape", [(100, 120), (100, 120, 1), (100, 120, 4)])
def test_rejects_non_bgr_inputs(shape):
    frame = np.random.default_rng(1698).integers(0, 256, shape, dtype=np.uint8)
    assert point_crop(frame, (60, 50)) is None

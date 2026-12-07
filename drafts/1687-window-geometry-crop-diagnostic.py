"""Supplemental source-excerpt diagnostic; not a native Optics integration test."""
from types import SimpleNamespace
from typing import Any

import cv2
import numpy as np
import pytest

from optics_framework.common import window_geometry
from optics_framework.common.error import Code, OpticsError
from optics_framework.common.session_liveness import raise_if_session_dead
from selenium.common.exceptions import InvalidSessionIdException, WebDriverException
from tests.units.fake_appium import AppiumServer, started_driver

StrategyManager = Any
Box = tuple[float, float, float, float]


def encode_numpy_to_png_bytes(image: np.ndarray) -> bytes:
    """
    Encodes a NumPy image (OpenCV BGR format) to raw PNG bytes.

    :param image: The input image as a NumPy array (BGR format).
    :return: PNG-encoded bytes.
    :raises ValueError: If the image is not a valid, non-empty NumPy array.
    """
    if image is None or not isinstance(image, np.ndarray):
        raise ValueError("Input image must be a valid NumPy array")

    if image.size == 0 or image.shape[0] == 0 or image.shape[1] == 0:
        raise ValueError("Input image is empty or has invalid dimensions")

    _, buffer = cv2.imencode('.png', image)
    return buffer.tobytes()


utils = SimpleNamespace(encode_numpy_to_png_bytes=encode_numpy_to_png_bytes)


def crop_png(manager: StrategyManager, box: Box) -> bytes | None:
    """The target as the screen shows it now, in the screenshot's pixels; None when there is no screenshot."""
    try:
        frame = manager.capture_screenshot()
    except OpticsError as e:
        raise_if_session_dead(e)
        return None
    source = next(iter(manager.element_source.instances), None)
    box_in_shot = (int(box[0]), int(box[1])), (int(box[2]), int(box[3]))
    scaled = window_geometry.scale_bboxes_for_screenshot([box_in_shot], source, frame)[0] or box_in_shot
    (x1, y1), (x2, y2) = scaled
    height, width = frame.shape[:2]
    x1, y1, x2, y2 = max(0, x1), max(0, y1), min(width, x2), min(height, y2)
    if x2 <= x1 or y2 <= y1:
        return None
    return utils.encode_numpy_to_png_bytes(frame[y1:y2, x1:x2])


@pytest.fixture
def frame():
    return np.arange(100 * 100 * 3, dtype=np.int32).astype(np.uint8).reshape(100, 100, 3)


def manager_for(monkeypatch, frame, answer, driver_type="appium"):
    server = AppiumServer()
    driver = started_driver(monkeypatch, server, {"platformName": "Android", "appium:automationName": "UiAutomator2"})
    server.answers["get_window_size"] = answer
    server.log.clear()
    source = SimpleNamespace(REQUIRED_DRIVER_TYPE=driver_type, driver=driver)
    manager = SimpleNamespace(capture_screenshot=lambda: frame, element_source=SimpleNamespace(instances=[source]))
    return manager, server


@pytest.mark.parametrize("answer,box,expected,driver_type,calls", [
    ({"width": 50, "height": 50}, (10, 20, 30, 40), (20, 40, 60, 80), "appium", 1),
    ({"width": 50, "height": 50}, (-10, 10, 30, 60), (0, 20, 60, 100), "appium", 1),
    ({"width": 50, "height": 25}, (10, 0, 30, 10), (20, 25, 60, 45), "appium", 1),
    ({"width": 100, "height": 100}, (10, 20, 30, 40), (10, 20, 30, 40), "appium", 1),
    (WebDriverException("temporary refusal"), (10, 20, 30, 40), (10, 20, 30, 40), "appium", 1),
    ({"width": 0, "height": 50}, (10, 20, 30, 40), (10, 20, 30, 40), "appium", 1),
    (InvalidSessionIdException("not called"), (10, 20, 30, 40), (10, 20, 30, 40), "selenium", 0),
])
def test_crop_pixels(monkeypatch, frame, answer, box, expected, driver_type, calls):
    manager, server = manager_for(monkeypatch, frame, answer, driver_type)
    png = crop_png(manager, box)
    assert png is not None
    decoded = cv2.imdecode(np.frombuffer(png, dtype=np.uint8), cv2.IMREAD_COLOR)
    x1, y1, x2, y2 = expected
    np.testing.assert_array_equal(decoded, frame[y1:y2, x1:x2])
    assert server.commands("get_window_size") == [("get_window_size",)] * calls


@pytest.mark.parametrize("box", [(60, 60, 70, 70), (10, 10, 10, 20)])
def test_empty_crop(monkeypatch, frame, box):
    manager, server = manager_for(monkeypatch, frame, {"width": 50, "height": 50})
    assert crop_png(manager, box) is None
    assert server.commands("get_window_size") == [("get_window_size",)]


@pytest.mark.parametrize("failure", ["raw", "normalized", "wrapped"])
def test_dropped_window_size(monkeypatch, frame, failure):
    raw = InvalidSessionIdException("dropped")
    error = raw
    if failure == "normalized":
        error = OpticsError(Code.E0106)
    elif failure == "wrapped":
        error = RuntimeError("wrapped driver refusal")
        error.__cause__ = raw
    manager, server = manager_for(monkeypatch, frame, error)
    with pytest.raises(OpticsError) as caught:
        crop_png(manager, (10, 20, 30, 40))
    assert caught.value.code == Code.E0106
    if failure == "normalized":
        assert caught.value is error
    else:
        assert caught.value.__cause__ is error
    assert server.commands("get_window_size") == [("get_window_size",)]

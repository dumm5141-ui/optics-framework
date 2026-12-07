"""Tracking-only coordinate contract for free-click crops, not a production API."""
import math
from types import SimpleNamespace

import numpy as np
import pytest
from optics_framework.common import window_geometry
from optics_framework.common.error import Code, OpticsError
from selenium.common.exceptions import InvalidSessionIdException, WebDriverException
from tests.units.fake_appium import AppiumServer, started_driver

from test_point_crop_v3 import point_crop


def appium_crop_window_box(source, frame, box):
    """Refuse unknown or ambiguous geometry; return the window-space crop box."""
    if frame is None or not window_geometry.is_appium_source(source):
        return None
    transform = window_geometry._pixel_scale_for_source(source, frame)
    if transform is None:
        return None
    sx, sy, ox, oy = transform
    if not all(math.isfinite(v) for v in transform) or min(sx, sy) <= 0:
        return None
    # The existing replay helper treats near-unit scales as identity, even with offsets.
    # Do not accept a crop whose measured center would disagree with that contract.
    if max(abs(sx - 1), abs(sy - 1)) <= window_geometry.LETTERBOX_RATIO_TOLERANCE:
        if transform != (1.0, 1.0, 0.0, 0.0):
            return None
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = box
    if not (ox <= x1 < x2 <= w - ox and oy <= y1 < y2 <= h - oy):
        return None
    return ((x1 - ox) / sx, (y1 - oy) / sy, (x2 - ox) / sx, (y2 - oy) / sy)


def source_for(monkeypatch, answer, kind="appium"):
    server = AppiumServer()
    driver = started_driver(monkeypatch, server, {"platformName": "Android"})
    server.answers["get_window_size"] = answer
    return SimpleNamespace(REQUIRED_DRIVER_TYPE=kind, driver=driver), server


@pytest.mark.parametrize("size,shape,point,expected", [
    ((120, 100), (100, 120), (60, 50), (60, 50)),
    ((60, 50), (100, 120), (60, 50), (30, 25)),
    ((40, 40), (100, 120), (60, 50), (20, 20)),
    ((40, 20), (100, 120), (60, 50), (20, 10)),
    ((20, 40), (100, 120), (60, 50), (10, 20)),
])
def test_known_transform_agrees_with_replay(monkeypatch, size, shape, point, expected):
    source, server = source_for(monkeypatch, dict(zip(("width", "height"), size)))
    frame = np.random.default_rng(1698).integers(0, 256, (*shape, 3), dtype=np.uint8)
    box, _ = point_crop(frame, point)
    mapped = appium_crop_window_box(source, frame, box)
    assert mapped is not None
    assert server.commands("get_window_size") == [("get_window_size",)]
    x1, y1, x2, y2 = mapped
    assert (round((x1 + x2) / 2), round((y1 + y2) / 2)) == expected
    assert window_geometry.screenshot_point_to_window(source, frame, point) == expected


@pytest.mark.parametrize("size,box", [
    ((120, 80), (36, 26, 84, 74)),  # unit-scale vertical bars: current inverse intentionally ignores offset
    ((100, 100), (36, 26, 84, 74)),  # unit-scale horizontal bars
    ((120, 99), (36, 26, 84, 74)),  # non-unit near-identity geometry
    ((40, 20), (36, 0, 84, 48)),  # crosses vertical bar
    ((20, 40), (0, 26, 48, 74)),  # crosses horizontal bar
    ((60, 50), (-1, 26, 48, 74)),
    ((60, 50), (36, 26, 121, 74)),
    ((60, 50), (36, 26, 36, 74)),
])
def test_refuses_unreliable_or_outside_window_crop(monkeypatch, size, box):
    source, _ = source_for(monkeypatch, dict(zip(("width", "height"), size)))
    frame = np.zeros((100, 120, 3), dtype=np.uint8)
    assert appium_crop_window_box(source, frame, box) is None


@pytest.mark.parametrize("answer", [{"width": 0, "height": 50}, WebDriverException("unavailable")])
def test_unknown_transform_is_not_identity(monkeypatch, answer):
    source, _ = source_for(monkeypatch, answer)
    assert appium_crop_window_box(source, np.zeros((100, 120, 3), dtype=np.uint8), (36, 26, 84, 74)) is None


def test_non_appium_does_not_guess_transform(monkeypatch):
    source, server = source_for(monkeypatch, {"width": 120, "height": 100}, kind="selenium")
    assert appium_crop_window_box(source, np.zeros((100, 120, 3), dtype=np.uint8), (36, 26, 84, 74)) is None
    assert not server.commands("get_window_size")


def test_dropped_session_is_not_an_unknown_transform(monkeypatch):
    source, _ = source_for(monkeypatch, InvalidSessionIdException("dropped"))
    with pytest.raises(OpticsError) as caught:
        appium_crop_window_box(source, np.zeros((100, 120, 3), dtype=np.uint8), (36, 26, 84, 74))
    assert caught.value.code == Code.E0106

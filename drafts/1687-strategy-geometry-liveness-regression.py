"""A dropped window-size read cannot admit an AOI match or draw invalid evidence."""
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
from selenium.common.exceptions import InvalidSessionIdException, WebDriverException

from optics_framework.common import utils
from optics_framework.common.error import Code, OpticsError
from optics_framework.common.strategies import StrategyManager, boxed_frame
from tests.units.fake_appium import AppiumServer, started_driver

ANDROID = {"platformName": "Android", "appium:automationName": "UiAutomator2", "appium:appPackage": "in.app"}


@pytest.mark.parametrize("operation", ["aoi", "annotation"])
@pytest.mark.parametrize("outcome", ["lost", "wrapped", "normalized", "temporary", "success"])
def test_window_read_failure_is_not_successful_geometry(monkeypatch, operation, outcome):
    server = AppiumServer()
    driver = started_driver(monkeypatch, server, ANDROID)
    lost = InvalidSessionIdException("window rect session dropped")
    wrapped = RuntimeError("read failed")
    wrapped.__cause__ = lost
    answer = {
        "lost": lost,
        "wrapped": wrapped,
        "normalized": OpticsError(Code.E0106),
        "temporary": WebDriverException("window rect unavailable"),
        "success": {"width": 100, "height": 200},
    }[outcome]
    server.answers["get_window_size"] = answer
    server.log.clear()
    source = SimpleNamespace(REQUIRED_DRIVER_TYPE="appium", driver=driver)
    frame = np.zeros((400, 200, 3), dtype=np.uint8)
    boxes = [((10, 20), (30, 40))]
    annotate = Mock(return_value=frame)
    monkeypatch.setattr(utils, "annotate", annotate)
    if operation == "aoi":
        manager = object.__new__(StrategyManager)
        strategy = SimpleNamespace(element_source=source)
        invoke = lambda: manager._within_aoi(strategy, (90, 180), 0, 0, 50, 50)
    else:
        invoke = lambda: boxed_frame(frame, source, lambda: boxes)
    if outcome in ("lost", "wrapped", "normalized"):
        with pytest.raises(OpticsError) as caught:
            invoke()
        assert caught.value.code == Code.E0106
        if outcome == "normalized":
            assert caught.value is answer
        else:
            assert caught.value.__cause__ is answer
        annotate.assert_not_called()
    elif operation == "aoi":
        assert invoke() is (outcome == "temporary")
        annotate.assert_not_called()
    else:
        assert invoke() is frame
        annotate.assert_called_once()
        copied, rendered = annotate.call_args.args
        assert copied is not frame
        np.testing.assert_array_equal(copied, frame)
        assert rendered == ([((20, 40), (60, 80))] if outcome == "success" else boxes)
    assert server.commands("get_window_size") == [("get_window_size",)]

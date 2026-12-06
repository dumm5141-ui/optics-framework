"""A session lost after screen capture must not produce successful screen elements."""
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
from selenium.common.exceptions import InvalidSessionIdException, WebDriverException

from optics_framework.api.verifier import Verifier
from optics_framework.common import utils
from optics_framework.common.error import Code, OpticsError
from tests.units.fake_appium import AppiumServer, started_driver

ANDROID = {"platformName": "Android", "appium:automationName": "UiAutomator2", "appium:appPackage": "in.app"}


@pytest.mark.parametrize("method", ["get_interactive_elements", "get_screen_elements"])
@pytest.mark.parametrize("outcome", ["lost", "wrapped", "normalized", "temporary", "success"])
def test_session_loss_during_bounds_scaling_is_not_a_success(monkeypatch, method, outcome):
    server = AppiumServer()
    driver = started_driver(monkeypatch, server, ANDROID)
    error = InvalidSessionIdException("session dropped during window rect")
    wrapped = RuntimeError("window rect failed")
    wrapped.__cause__ = error
    answer = {
        "lost": error,
        "wrapped": wrapped,
        "normalized": OpticsError(Code.E0106),
        "temporary": WebDriverException("window rect unavailable"),
        "success": {"width": 100, "height": 200},
    }[outcome]
    server.answers["get_window_size"] = answer
    server.log.clear()
    frame = np.zeros((400, 200, 3), dtype=np.uint8)
    elements = [{"text": "Pay", "bounds": {"x1": 10, "y1": 20, "x2": 30, "y2": 40}}]
    instance = object.__new__(Verifier)
    instance.strategy_manager = SimpleNamespace(
        capture_screenshot=Mock(return_value=frame),
        get_interactive_elements=Mock(return_value=elements),
    )
    instance.element_source = SimpleNamespace(
        active_instance=SimpleNamespace(REQUIRED_DRIVER_TYPE="appium", driver=driver),
    )
    instance.capture_output_dir = None
    save, encode = Mock(), Mock(return_value="encoded frame")
    monkeypatch.setattr(utils, "save_interactable_elements", save)
    monkeypatch.setattr(utils, "encode_numpy_to_base64", encode)
    if outcome in ("lost", "wrapped", "normalized"):
        with pytest.raises(OpticsError) as caught:
            getattr(instance, method)()
        assert caught.value.code == Code.E0106
        if outcome == "normalized":
            assert caught.value is answer
        else:
            assert caught.value.__cause__ is answer
        save.assert_not_called()
        encode.assert_not_called()
    else:
        result = getattr(instance, method)()
        scaled = {"x1": 20, "y1": 40, "x2": 60, "y2": 80} if outcome == "success" else {
            "x1": 10, "y1": 20, "x2": 30, "y2": 40,
        }
        expected = [{"text": "Pay", "bounds": scaled}]
        if method == "get_screen_elements":
            assert result == {"screenshot": "encoded frame", "elements": expected}
            encode.assert_called_once_with(frame)
        else:
            assert result == expected
            encode.assert_not_called()
        save.assert_called_once_with(expected, output_dir=None)
    instance.strategy_manager.capture_screenshot.assert_called_once_with()
    instance.strategy_manager.get_interactive_elements.assert_called_once_with(None, compact=False)
    assert server.commands("get_window_size") == [("get_window_size",)]

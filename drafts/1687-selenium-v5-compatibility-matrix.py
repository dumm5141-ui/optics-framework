"""Supplemental compatibility test for the focused Selenium HTTP-error draft.

Run in the patched Optics checkout with the locked Selenium dependency.
The upstream ErrorHandler is the oracle for canonical W3C error behavior;
legacy envelope metadata must not change that observable behavior.
"""

import json

import pytest
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.remote.errorhandler import ErrorCode, ErrorHandler

from optics_framework.engines.drivers._webdriver_errors import HttpStatusErrorHandler


ERRORS = sorted({
    value
    for name, codes in vars(ErrorCode).items()
    if not name.startswith("_") and isinstance(codes, list)
    for value in codes
    if isinstance(value, str)
})


@pytest.mark.parametrize("error", ERRORS)
@pytest.mark.parametrize("shape", ["http", "mixed_http", "direct_6", "direct_13"])
def test_w3c_error_compatibility(error, shape):
    value = {
        "error": error,
        "message": "reason",
        "screen": "screen marker",
        "stacktrace": "first\nsecond",
        "data": {"text": "alert marker"},
    }
    canonical = {"status": 500, "value": json.dumps({"value": value})}
    with pytest.raises(WebDriverException) as baseline:
        ErrorHandler().check_response(canonical)

    if shape == "http":
        response = canonical
    elif shape == "mixed_http":
        response = {
            "status": 500,
            "value": json.dumps({"status": 6, "sessionId": "", "value": value}),
        }
    else:
        response = {"status": int(shape.split("_")[1]), "sessionId": "", "value": value}

    before = json.dumps(response, sort_keys=True)
    with pytest.raises(WebDriverException) as candidate:
        HttpStatusErrorHandler().check_response(response)
    assert type(candidate.value) is type(baseline.value)
    assert vars(candidate.value) == vars(baseline.value)
    assert json.dumps(response, sort_keys=True) == before

"""Supplemental protocol classification matrix; isolated pinned source modules."""
import copy
import json
import os
from itertools import product

import pytest
from selenium.common.exceptions import InvalidSessionIdException, WebDriverException
from selenium.webdriver.remote.errorhandler import ErrorHandler
from optics_framework.engines.drivers._webdriver_errors import HttpStatusErrorHandler

# Expected outcomes encode the JSON Wire NoSuchDriver and unnamed unknown-error
# conventions from #1687. An explicit W3C error takes precedence over them.
LEGACY = [
    (0, False, False), (6, True, True), (7, False, False),
    (13, True, False), (None, True, False), (400, False, False),
    ('unknown error', False, False),
]
VALUES = [None, False, True, 0, 6, 13, [], [1], {}, '', 'oops',
          {'message': 'm'}, {'error': 42}, {'error': []}, {'error': {'x': 1}}]
W3C = [({'error': 'unknown error'}, False),
       ({'error': 'invalid session id'}, True),
       ({'error': 'no such element', 'stacktrace': [None]}, False),
       ({'error': 'unexpected alert open', 'data': None}, False)]
CASES = []
for (code, unnamed, named), sid in product(LEGACY, ['', 'old', None]):
    for value in VALUES:
        CASES.append(({'status': code, 'sessionId': sid, 'value': value}, named if sid else unnamed))
    for value, lost in W3C:
        CASES.append(({'status': code, 'sessionId': sid, 'value': value}, lost))
for value in VALUES:
    CASES.extend([(value, False), ({'value': value}, False)])
for value, lost in W3C:
    CASES.extend([(value, False), ({'value': value}, lost)])


@pytest.mark.parametrize('status', [400, 404, 500, 502, 503])
@pytest.mark.parametrize('body,lost', CASES)
def test_failed_http_preserves_session_classification(status, body, lost):
    handler = HttpStatusErrorHandler() if os.environ.get('CANDIDATE', '1') == '1' else ErrorHandler()
    response = {'status': status, 'value': json.dumps(body)}
    original = copy.deepcopy(response)
    with pytest.raises(WebDriverException) as caught:
        handler.check_response(response)
    assert isinstance(caught.value, InvalidSessionIdException) is lost
    assert response == original

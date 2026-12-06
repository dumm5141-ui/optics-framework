"""Decoded HTTP-200 JSON Wire failures with malformed optional diagnostics."""
import copy
import os
from itertools import product

import pytest
from selenium.common.exceptions import InvalidSessionIdException, WebDriverException
from selenium.webdriver.remote.errorhandler import ErrorHandler
from optics_framework.engines.drivers._webdriver_errors import HttpStatusErrorHandler

VALUES = [None, False, True, 0, 6, 13, [], [1], {}, '', 'oops',
          {'message': 'm'}, {'error': 42}, {'error': []}, {'error': {'x': 1}},
          {'message': 'm', 'stacktrace': [None]}]
W3C = ['no such element', 'invalid session id', 'invalid argument', 'unknown error', 'unexpected alert open']
DIAGNOSTICS = [{}, {'stacktrace': [None]}, {'stacktrace': 42}, {'data': None}, {'data': 42}]


def handler():
    return HttpStatusErrorHandler() if os.environ.get('CANDIDATE', '1') == '1' else ErrorHandler()


@pytest.mark.parametrize('code,sid,value', list(product([6, 13], ['', 'old', None], VALUES)))
def test_legacy_decoded_failure(code, sid, value):
    response = {'status': code, 'sessionId': sid, 'value': value}
    before = copy.deepcopy(response)
    with pytest.raises(WebDriverException) as caught:
        handler().check_response(response)
    assert type(caught.value) is (InvalidSessionIdException if code == 6 or not sid else WebDriverException)
    assert response == before


@pytest.mark.parametrize('code,sid', list(product([6, 13], ['', 'old', None])))
def test_legacy_missing_value(code, sid):
    response = {'status': code, 'sessionId': sid}
    before = copy.deepcopy(response)
    with pytest.raises(WebDriverException) as caught:
        handler().check_response(response)
    assert type(caught.value) is (InvalidSessionIdException if code == 6 or not sid else WebDriverException)
    assert response == before


@pytest.mark.parametrize('code,sid,error,diagnostics', list(product([6, 13], ['', 'old', None], W3C, DIAGNOSTICS)))
def test_explicit_w3c_type_survives_malformed_diagnostics(code, sid, error, diagnostics):
    import json
    canonical = {'status': 500, 'value': json.dumps({'value': {'error': error, 'message': 'server reason'}})}
    with pytest.raises(WebDriverException) as oracle:
        ErrorHandler().check_response(canonical)
    response = {'status': code, 'sessionId': sid,
                'value': {'error': error, 'message': 'server reason', **diagnostics}}
    before = copy.deepcopy(response)
    with pytest.raises(WebDriverException, match='server reason') as caught:
        handler().check_response(response)
    assert type(caught.value) is type(oracle.value)
    assert response == before

import json
import time

import pytest

from optics_framework.helper import updates


@pytest.fixture
def cache(tmp_path, monkeypatch):
    monkeypatch.setenv('OPTICS_HOME', str(tmp_path))
    for name in ('CI', 'OPTICS_NO_UPDATE_CHECK', 'DO_NOT_TRACK'):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(updates, 'VERSION', '1.11.0')
    return tmp_path / 'update.json'


def write_cache(cache, releases, latest='99.0', seen=updates.VERSION):
    cache.write_text(json.dumps(dict(checked=time.time(), latest=latest, releases=releases, seen=seen)), encoding='utf-8')


@pytest.mark.parametrize('bad', [42, None, {'headline': 123}, {'url': ['bad']}])
def test_malformed_headline_does_not_break_notice(cache, bad):
    write_cache(cache, {'99.0': bad, '98.0': {'headline': 'Valid older release'}})
    lines = updates.notice_lines(wait=False)
    assert lines[0].startswith('Optics 99.0 is out')
    assert lines[1:] == ['  98.0: Valid older release']


def test_valid_headline_kept(cache):
    write_cache(cache, {'99.0': {'headline': 'A valid release', 'url': 'https://example.com'}})
    assert updates.notice_lines(wait=False)[1:] == ['  99.0: A valid release https://example.com']


def test_invalid_current_release_headline(cache):
    write_cache(cache, {updates.VERSION: {'headline': False, 'url': 123}}, latest=updates.VERSION, seen='')
    assert updates.notice_lines(wait=False) == []


def test_invalid_json_returns_empty_state(cache):
    cache.write_text('{broken', encoding='utf-8')
    assert updates.notice_lines(wait=False) == []


@pytest.mark.parametrize("releases", [None, 42, [[42, {"headline": "bad"}]], "invalid"])
def test_malformed_release_mapping_keeps_newer_version(cache, releases):
    write_cache(cache, releases)
    assert updates.notice_lines(wait=False) == [
        "Optics 99.0 is out (you have 1.11.0). Run `optics upgrade`."
    ]

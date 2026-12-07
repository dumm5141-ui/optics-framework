"""Supplemental diagnostic: actual stdlib/Rich logging and mocked startup."""
import io
import logging
from unittest.mock import Mock

import pytest
from rich.console import Console
from rich.logging import RichHandler
from optics_framework.helper import serve


@pytest.mark.parametrize('workers', [1, 2])
@pytest.mark.parametrize('level', [logging.NOTSET, logging.WARNING])
def test_builder_message_obeys_actual_console_logging(monkeypatch, workers, level):
    logger = logging.getLogger('optics.internal')
    root = logging.getLogger()
    observed = [root, logger, *(logging.getLogger(n) for n in ('uvicorn.access', 'uvicorn.error', 'uvicorn'))]
    state = [(lg, lg.handlers[:], lg.level, lg.propagate) for lg in observed]
    output = io.StringIO()
    handler = RichHandler(console=Console(file=output, width=180, color_system=None), show_time=False, show_path=False)
    try:
        logger.handlers = [handler]
        logger.setLevel(level)
        logger.propagate = False
        root.setLevel(logging.WARNING)
        monkeypatch.setattr(serve, 'internal_logger', logger)
        monkeypatch.setattr(serve, 'warn_if_exposed', Mock())
        monkeypatch.setattr(serve.updates, 'refresh_in_background', Mock())
        monkeypatch.setattr(serve, '_warn_multiworker_drain', Mock())
        one = Mock()
        many = Mock()
        monkeypatch.setattr(serve, '_serve_one_process', one)
        monkeypatch.setattr(serve.uvicorn, 'run', many)
        serve.run_uvicorn_server(host='::', port=8765, workers=workers)
        if workers == 1:
            one.assert_called_once()
            many.assert_not_called()
        else:
            many.assert_called_once()
            one.assert_not_called()
        if level == logging.NOTSET:
            assert 'Test builder: http://[::1]:8765/builder' in output.getvalue()
        else:
            assert 'Test builder:' not in output.getvalue()
    finally:
        for lg, handlers, old_level, propagate in state:
            lg.handlers = handlers
            lg.setLevel(old_level)
            lg.propagate = propagate
        handler.close()

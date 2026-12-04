"""Regression coverage for the synchronous coroutine bridge."""
import asyncio
import threading

import pytest

from optics_framework.common.async_utils import run_async
from optics_framework.common.error import Code, OpticsError


async def _value():
    return 42


def test_run_async_from_sync():
    assert run_async(_value(), timeout=5) == 42


def test_run_async_from_another_running_loop():
    async def outer():
        return run_async(_value(), timeout=5)

    assert asyncio.run(outer()) == 42


def test_run_async_cancels_on_timeout():
    started = threading.Event()
    cancelled = threading.Event()

    async def slow():
        started.set()
        try:
            await asyncio.sleep(30)
        finally:
            cancelled.set()

    with pytest.raises(OpticsError, match="Timed out after") as exc:
        run_async(slow(), timeout=1)
    assert exc.value.code == Code.E0102
    assert started.is_set()
    assert cancelled.wait(5)


def test_run_async_rejects_wait_on_its_own_loop():
    async def outer():
        coro = _value()
        with pytest.raises(OpticsError, match="Cannot synchronously wait on the background event loop") as exc:
            run_async(coro, timeout=0.05)
        assert exc.value.code == Code.E0102
        assert coro.cr_frame is None

    run_async(outer(), timeout=5)
    assert run_async(_value(), timeout=5) == 42

# Builder discovery v2: supplemental loopback diagnostic

Tracking-only reproducibility record. Do not apply these fixtures to a production checkout. Use a disposable directory with the two exact source files from upstream `5d99dcec9e5fcd25570106f0f219f8c77b25a7a4`: `optics_framework/helper/serve.py` (baseline blob `3ccf2b5d268897c3ddfd66ad717327c52c6f5aad`) and `optics_framework/common/server_ops.py` (`1e53a347539a09b7c59b142412f2b56d631c38e7`). The builder v2 patch at `3f20b6a0ffcc8b892b25be5233232206d522a711` gives serve.py blob `a939db83a2086c1a226b30fce4803541051b05af`. Use Python 3.13.5, pytest, FastAPI, Uvicorn and Pydantic on Linux. This diagnostic uses real sockets and processes but a minimal ASGI fixture, not the full framework or actual builder router. Fixed-port allocation has a small bind race; shutdown test uses POSIX signals. No external network calls.

Create these disposable stub modules:

`optics_framework/common/logging_config.py`
```python
import logging
internal_logger = logging.getLogger('optics.internal')
```

`optics_framework/common/http_guard.py`
```python
def warn_if_exposed(server, host):
    pass
```

`optics_framework/helper/updates.py`
```python
def refresh_in_background(*args, **kwargs):
    pass
```

`optics_framework/common/expose_api.py` (local fixture hash `4b10202918ff5a3a7399a6d99e06eef738c70f96`)
```python
from types import SimpleNamespace
from fastapi import FastAPI
from optics_framework.common.server_ops import ServerState, add_probes

app = FastAPI()
session_manager = SimpleNamespace(limit=0)
server_state = ServerState(lambda: 0, lambda: session_manager.limit)
add_probes(app, server_state)

@app.get('/builder')
def builder():
    return {'builder_fixture': True, 'limit': session_manager.limit}
```

`run_builder_loopback.py` (local hash `d823df6fd1e7cb251b8592fddba13de8c91fc4ce`)
```python
import logging
import sys
from optics_framework.common.logging_config import internal_logger
from optics_framework.helper.serve import run_uvicorn_server

if __name__ == '__main__':
    internal_logger.handlers = [logging.StreamHandler()]
    internal_logger.propagate = False
    run_uvicorn_server(host='127.0.0.1', port=int(sys.argv[1]), workers=int(sys.argv[2]))
```

`tests/test_builder_loopback_diagnostic.py` (local hash `ef96d20ee9a19e12ba0ad2377107a7de7e07c6ce`)
```python
"""Run the exact serve module on real Uvicorn, with a minimal local ASGI fixture."""
import http.client
import json
import os
from pathlib import Path
import queue
import re
import signal
import socket
import subprocess
import sys
import threading
import time

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('workers', [1, 2])
@pytest.mark.parametrize('dynamic', [False, True])
def test_loopback_builder_startup(workers, dynamic):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = 0 if dynamic else sock.getsockname()[1]
    env = dict(os.environ, OPTICS_MAX_SESSIONS='3', OPTICS_DRAIN_TIMEOUT_S='0')
    process = subprocess.Popen(
        [sys.executable, str(ROOT / 'run_builder_loopback.py'), str(port), str(workers)],
        cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, start_new_session=True,
    )
    lines = []
    events = queue.Queue()

    def read_output():
        for line in process.stdout:
            lines.append(line)
            events.put(line)

    reader = threading.Thread(target=read_output, daemon=True)
    reader.start()
    try:
        deadline = time.monotonic() + 10
        actual = None
        while time.monotonic() < deadline and process.poll() is None:
            try:
                line = events.get(timeout=0.1)
            except queue.Empty:
                continue
            match = re.search(r'Uvicorn running on http://127\.0\.0\.1:(\d+)', line)
            if match:
                actual = int(match.group(1))
                break
        assert actual, ''.join(lines)
        if not dynamic:
            assert actual == port
        result = None
        while time.monotonic() < deadline:
            conn = http.client.HTTPConnection('127.0.0.1', actual, timeout=0.3)
            try:
                conn.request('GET', '/builder')
                response = conn.getresponse()
                result = (response.status, json.loads(response.read()))
                break
            except (OSError, http.client.HTTPException):
                continue
            finally:
                conn.close()
        assert result == (200, {'builder_fixture': True, 'limit': 3 if workers == 1 else 0}), ''.join(lines)
        conn = http.client.HTTPConnection('127.0.0.1', actual, timeout=1)
        try:
            conn.request('GET', '/readyz')
            response = conn.getresponse()
            assert response.status == 200
            assert json.loads(response.read()) == {'status': 'ready'}
        finally:
            conn.close()
    finally:
        if process.poll() is None:
            process.send_signal(signal.SIGTERM)
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=5)
        reader.join(timeout=2)
        process.stdout.close()
    log = ''.join(lines)
    expected = ('Test builder: open /builder on the port reported by Uvicorn.' if dynamic
                else f'Test builder: http://127.0.0.1:{actual}/builder')
    assert expected in log, log
    assert 'Application shutdown complete' in log, log
```

Run `python -m pytest -q tests/test_builder_loopback_diagnostic.py` from the disposable directory. Original: 4 failed in 7.16s, all at missing discovery-message assertion (HTTP and readiness assertions succeeded). Candidate: 4 passed in 7.47s. Combined candidate suite with prior 20 isolated tests: 24 passed in 7.32s. Actual upstream test-quality hook passed the loopback test file. Full native pre-commit and repository suite remain outstanding.

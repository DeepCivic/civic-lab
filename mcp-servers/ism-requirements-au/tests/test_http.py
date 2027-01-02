"""HTTP mode, started the way a user starts it. The SDK's 1.x and 2.x take the address differently, and only a real
request shows whether the server came up and which Host headers it answers."""

import http.client
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
INITIALIZE = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}}})

CALL = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "review_project", "arguments": {
    "entity_type": "private_sector", "files": [{"path": "app.py", "content": "x = 1\n"}]}}})


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _post(port: int, host_header: str, body: str) -> tuple[int, str]:
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    try:
        c.request("POST", "/mcp", body, {"Host": host_header, "Content-Type": "application/json",
                                         "Accept": "application/json, text/event-stream"})
        r = c.getresponse()
        return r.status, r.read().decode("utf-8")
    finally:
        c.close()


@pytest.mark.parametrize("bind,host_header,status", [
    ("0.0.0.0", "mcp.example.test", 200),
    ("127.0.0.1", "localhost", 200),
    ("127.0.0.1", "mcp.example.test", 421),  # loopback keeps the SDK's guard against DNS rebinding
])
def test_http_mode_answers(tmp_path, bind, host_header, status):
    port = _free_port()
    env = {**os.environ, "HOST": bind, "PORT": str(port), "PYTHONPATH": str(SRC), "ISM_REQUIREMENTS_AU_ROOTS": str(tmp_path)}
    log = tmp_path / "server.log"
    with log.open("wb") as out:
        p = subprocess.Popen([sys.executable, "-m", "ism_requirements_au", "serve", "--http"], env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=out)
        try:
            deadline = time.monotonic() + 60
            while True:
                assert p.poll() is None, log.read_text(encoding="utf-8", errors="replace")
                try:
                    got, _ = _post(port, f"{host_header}:{port}", INITIALIZE)
                    break
                except ConnectionRefusedError:
                    assert time.monotonic() < deadline, "the server did not start listening within 60 seconds"
                    time.sleep(0.2)
            # A host may send each request to a different copy of the server, so a call must work with no session before it.
            called, answer = _post(port, f"{host_header}:{port}", CALL)
        finally:
            p.kill()
            p.wait()
    assert got == called == status
    assert status != 200 or '"isError":false' in answer.replace(" ", ""), answer

"""HTTP mode, started the way a user starts it. The SDK's 1.x and 2.x take the address differently, and only a real
request shows whether the server came up and which Host headers it answers."""

import http.client
import json
import os
import socket
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
INITIALIZE = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}}})

CALL = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "check_spelling", "arguments": {
    "text": "The color of the sky"}}})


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


def _call(port: int, tool: str, text: str) -> tuple[int, str]:
    return _post(port, f"localhost:{port}", json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
        "name": tool, "arguments": {"text": text}}}))


@contextmanager
def _serving(tmp_path, bind: str):
    """The port of a server that is listening."""
    port = _free_port()
    env = {**os.environ, "HOST": bind, "PORT": str(port), "PYTHONPATH": str(SRC)}
    log = tmp_path / "server.log"
    with log.open("wb") as out:
        p = subprocess.Popen([sys.executable, "-m", "writing_au.server", "--http"], env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=out)
        try:
            deadline = time.monotonic() + 60
            while True:
                assert p.poll() is None, log.read_text(encoding="utf-8", errors="replace")
                try:
                    _post(port, f"localhost:{port}", INITIALIZE)
                    break
                except ConnectionRefusedError:
                    assert time.monotonic() < deadline, "the server did not start listening within 60 seconds"
                    time.sleep(0.2)
            yield port
        finally:
            p.kill()
            p.wait()


@pytest.mark.parametrize("bind,host_header,status", [
    ("0.0.0.0", "mcp.example.test", 200),
    ("127.0.0.1", "localhost", 200),
    ("127.0.0.1", "mcp.example.test", 421),  # loopback keeps the SDK's guard against DNS rebinding
])
def test_http_mode_answers(tmp_path, bind, host_header, status):
    with _serving(tmp_path, bind) as port:
        got, _ = _post(port, f"{host_header}:{port}", INITIALIZE)
        # A host may send each request to a different copy of the server, so a call must work with no session before it.
        called, answer = _post(port, f"{host_header}:{port}", CALL)
    assert got == called == status
    assert status != 200 or '"isError":false' in answer.replace(" ", ""), answer


def test_one_slow_request_does_not_hold_up_the_others(tmp_path):
    # Each made-up word is compared with the whole dictionary to find suggestions, so these take several seconds.
    made_up = " ".join("q" + a + "x" + b + "zv" for a in "abcdefgh" for b in "abcdefgh")
    answers: list[str] = []
    with _serving(tmp_path, "127.0.0.1") as port:
        slow = threading.Thread(target=lambda: answers.append(_call(port, "check_spelling", made_up)[1]))
        slow.start()
        time.sleep(0.3)
        answered = 0
        while slow.is_alive():
            assert "Foundation" in _call(port, "get_reading_level", "The cat sat on the mat.")[1]
            answered += slow.is_alive()
        slow.join()
    assert answered >= 3, "the others were answered only after the slow request finished"
    assert "Only the first 50 different misspelled words have suggestions" in answers[0]


def test_text_that_is_too_long_is_refused_over_http_and_says_so(tmp_path):
    with _serving(tmp_path, "127.0.0.1") as port:
        for tool in ("check_spelling", "check_grammar", "get_reading_level"):
            assert "nothing was checked" in _call(port, tool, "word " * 10_001)[1], tool
            assert "nothing was checked" not in _call(port, tool, "word\n\n" * 8_000)[1], tool
        _, answer = _call(port, "check_grammar", ",a" * 2_000)
        found = json.loads(next(line[6:] for line in answer.splitlines() if line.startswith("data: ")))["result"]["structuredContent"]
        assert (found["issue_count"], len(found["issues"])) == (4_000 // 2, 1_000) and "first 1,000 issues" in found["note"]

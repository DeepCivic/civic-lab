"""Over HTTP, a review of what a stranger sent runs in a process of its own, so that it can be stopped."""

import threading
import time
from pathlib import Path

import pytest

from privacy_review_au import apart, server
from privacy_review_au.server import ProjectFile, ToolError

# One detector takes time in proportion to the square of this file's length: about a minute for these blank lines.
SLOW = [ProjectFile(path="package.json", content="\n" * 40_000)]


def test_a_review_that_takes_too_long_is_stopped_and_says_so(monkeypatch):
    monkeypatch.setattr(server, "_HTTP", True)
    monkeypatch.setattr(apart, "SECONDS", 3)
    longest, stop = 0.0, threading.Event()

    def another_caller():
        nonlocal longest
        last = time.monotonic()
        while not stop.wait(0.05):
            longest, last = max(longest, time.monotonic() - last), time.monotonic()

    other = threading.Thread(target=another_caller)
    other.start()
    try:
        with pytest.raises(ToolError, match="stopped after 3 seconds, so nothing was reviewed"):
            server.review_project(files=SLOW)
    finally:
        stop.set()
        other.join()
    assert longest < 2, "the rest of the server waited for the review"


def test_the_result_is_the_same_as_in_the_servers_own_process(monkeypatch):
    bad = Path(__file__).parent / "fixtures" / "bad"
    files = [ProjectFile(path=p.relative_to(bad).as_posix(), content=p.read_text(encoding="utf-8")) for p in bad.rglob("*") if p.is_file()]
    seen = [{"kind": "third_party_disclosure", "fact": "The team shares email addresses with a mailing service.", "source": "team"}]
    calls = [
        lambda: server.review_project(files=files, observations=seen),
        lambda: server.review_project(path=str(bad), documents=[str(bad)]),
        lambda: server.interrogate("F001", files=files),
        lambda: server.threshold_assessment(files=files, observations=seen),
        lambda: server.scan_repository(files=files),
        lambda: server.scan_repository(path=str(bad)),
    ]
    here = [call() for call in calls]
    monkeypatch.setattr(server, "_HTTP", True)
    monkeypatch.setattr(apart, "here", None)  # so that nothing is reviewed in this process
    assert [call() for call in calls] == here and here[0]["findings"]


def test_a_full_server_says_so_and_recovers(monkeypatch):
    monkeypatch.setattr(server, "_HTTP", True)
    monkeypatch.setattr(apart, "WAIT", 0.1)
    monkeypatch.setattr(apart, "_TURNS", threading.BoundedSemaphore(1))
    small = [ProjectFile(path="a.py", content="x = 1\n")]
    with apart._TURNS, pytest.raises(ToolError, match="busy"):
        server.review_project(files=small)
    for _ in range(2):  # a review gives its turn back
        assert server.review_project(files=small)


def test_a_refusal_reads_the_same(monkeypatch):
    def refusal() -> str:
        with pytest.raises(ToolError) as e:
            server.review_project(files=[ProjectFile(path="../a.py", content="x")])
        return str(e.value)

    here = refusal()
    monkeypatch.setattr(server, "_HTTP", True)
    assert refusal() == here and "not a path inside the project" in here

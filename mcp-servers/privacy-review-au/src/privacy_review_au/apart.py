"""Do a review in a process of its own, with a time limit.

Over HTTP the text comes from strangers, and a small file can be written so that a detector's pattern takes hours to match.
Python can neither interrupt a match nor answer another request during one, so in the server's own process that file would
stop the server for everyone. In a process of its own it is stopped, and only the person who sent it is affected.
"""

from __future__ import annotations

import json
import signal
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

from . import kb as _kb
from . import review as _rv
from .scan.scanner import scan_path

SECONDS = 35  # with WAIT, under the 60 seconds after which common MCP clients give up
WAIT = 20
_TURNS = threading.BoundedSemaphore(2)  # each review holds its own copy of everything that was sent


def here(task: str, how: dict[str, Any]) -> dict:
    how = {**how, "path": Path(how["path"]) if how["path"] else None}
    if task == "scan":
        return scan_path(_kb.load(), how.pop("path"), **how)
    return _rv.build(_kb.load(), **{**how, "documents": [Path(d) for d in how["documents"]]})


def run(task: str, how: dict[str, Any]) -> dict:
    """The same result as here(), from a process that is stopped if it takes too long."""
    if not _TURNS.acquire(timeout=WAIT):
        raise ValueError("The server is busy with other reviews, so nothing was reviewed. Try again in a minute")
    try:
        # -P: don't look for modules in the folder the server was started in, which can be the project under review.
        done = subprocess.run([sys.executable, "-P", "-m", __name__], input=json.dumps([task, how]).encode(),
                              capture_output=True, timeout=SECONDS, check=False)
    except subprocess.TimeoutExpired:
        raise ValueError(f"The review was stopped after {SECONDS} seconds, so nothing was reviewed. Send fewer files at a time, and leave "
                         "out data and generated files") from None
    finally:
        _TURNS.release()
    if done.returncode:
        raise ValueError("The review stopped unexpectedly, so nothing was reviewed")
    answer = json.loads(done.stdout)
    if "refused" in answer:
        raise ValueError(answer["refused"])
    return answer["result"]


def main() -> None:
    if hasattr(signal, "alarm"):
        signal.alarm(SECONDS + 5)  # so that it still ends if the server went away first
    try:
        answer = {"result": here(*json.load(sys.stdin))}
    except (ValueError, KeyError, OSError) as exc:
        answer = {"refused": str(exc)}
    print(json.dumps(answer))


if __name__ == "__main__":
    main()

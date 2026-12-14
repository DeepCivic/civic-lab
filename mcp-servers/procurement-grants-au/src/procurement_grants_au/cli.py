"""procurement-grants-au: serve the MCP server, or look things up from the command line.

  procurement-grants-au                           serve over stdio (what MCP clients launch)
  procurement-grants-au serve [--http --host H --port P]
  procurement-grants-au status                    versions, counts, sources
  procurement-grants-au find WORDS... [--limit N] passages matching the words
  procurement-grants-au passage ID                one passage in full
"""

from __future__ import annotations

import argparse
import json
import os
import sys


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="procurement-grants-au", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("serve")
    s.add_argument("--http", action="store_true")
    s.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    s.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    sub.add_parser("status")
    f = sub.add_parser("find")
    f.add_argument("words", nargs="+")
    f.add_argument("--limit", type=int, default=10)
    g = sub.add_parser("passage")
    g.add_argument("id")
    a = ap.parse_args(argv)
    if a.cmd in (None, "serve"):
        from .server import main as serve

        serve(http=getattr(a, "http", False), host=getattr(a, "host", "127.0.0.1"), port=getattr(a, "port", 8000))
        return
    from . import server

    try:
        if a.cmd == "status":
            out = server.dataset_status()
        elif a.cmd == "find":
            out = server.find_passages(" ".join(a.words), limit=a.limit)
        else:
            out = server.get_passage(a.id)
    except Exception as exc:  # a tool error is a message and exit 2, not a traceback
        print(f"procurement-grants-au: {exc}", file=sys.stderr)
        sys.exit(2)
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    print()

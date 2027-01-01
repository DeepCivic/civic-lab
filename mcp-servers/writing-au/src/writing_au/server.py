"""Australian Writing MCP server.

Exposes three deterministic content-quality tools over MCP (stdio):
  * check_spelling     - Australian English spelling
  * check_grammar      - rule-based grammar / punctuation / usage
  * get_reading_level  - Australian school year reading level

Run with:  python -m writing_au.server
"""

from __future__ import annotations

import functools
import os
import sys
from collections.abc import Callable
from typing import Any

import anyio.to_thread
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations

from .grammar import check_grammar as _check_grammar
from .readability import get_reading_level as _get_reading_level
from .spelling import check_spelling as _check_spelling

mcp = FastMCP("writing-au")
# Every tool here only reads, answers the same way each time and contacts nothing outside.
READS = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)

# Over HTTP the text comes from strangers, and one server answers all of them. These keep the work and memory one request can
# ask for small. They depend only on the text, so the same text always gets the same answer.
MAX_CHARACTERS = 50_000  # about 8,000 words
SUGGEST_FOR = 50
MAX_ISSUES = 1_000  # text made only of mistakes would otherwise get an answer 200 times its own size
_http = False


def text_tool(title: str) -> Callable[[Callable[[str], dict]], Callable[[str], dict]]:
    """The SDK runs a plain function where it answers requests, so everyone else would wait for it. In a thread they don't."""
    def add(fn: Callable[[str], dict]) -> Callable[[str], dict]:
        @functools.wraps(fn)
        async def in_a_thread(text: str) -> dict[str, Any]:
            if _http and len(text) > MAX_CHARACTERS:
                raise ToolError(f"The text has {len(text):,} characters and this server takes {MAX_CHARACTERS:,} at a time, so nothing was "
                                "checked. Send it in parts")
            result = await anyio.to_thread.run_sync(fn, text)
            if _http and len(result.get("issues", ())) > MAX_ISSUES:
                result["issues"] = result["issues"][:MAX_ISSUES]
                result["note"] = " ".join(filter(None, [result.get("note"), f"Only the first {MAX_ISSUES:,} issues are listed."]))
            return result

        mcp.tool(title=title, annotations=READS)(in_a_thread)
        return fn

    return add


@text_tool("Check Australian spelling")
def check_spelling(text: str) -> dict[str, Any]:
    """Check text against Australian English spelling.

    Flags American spellings (e.g. color -> colour) as 'americanism' and words
    absent from the Australian English dictionaries as 'misspelling', with
    suggested corrections for each. Abbreviations (GST), coined names (AusTender)
    and web addresses are skipped.
    """
    return _check_spelling(text, SUGGEST_FOR if _http else None)


@text_tool("Check grammar and usage")
def check_grammar(text: str) -> dict[str, Any]:
    """Check text for grammar, punctuation and usage errors.

    Deterministic checks: 500+ curated phrase corrections (idioms, eggcorns,
    usage errors), dialect-aware a/an agreement, repeated words, spacing,
    punctuation, capitalisation and 'could of' -> 'could have'. Each issue has a
    'rule', an 'offset'/'length' span, and a 'suggestion'.

    These are advisory, high-precision rules, not a full grammatical parser:
    apply suggestions using judgment rather than blindly (a correct sentence may
    still be flagged in rare cases), and note that genuine errors needing
    sentence-level understanding may not be caught.
    """
    return _check_grammar(text)


@text_tool("Get the reading level")
def get_reading_level(text: str) -> dict[str, Any]:
    """Calculate the Australian school year reading level of text.

    Returns the equivalent Australian year level, an approximate reading age,
    the Flesch-Kincaid grade and Flesch reading-ease score, plus supporting
    metrics.
    """
    return _get_reading_level(text)


def main() -> None:
    """Run the server.

    Default transport is stdio (a local client spawns this as a subprocess).
    Pass ``--http`` (or set ``MCP_TRANSPORT=http``) to serve streamable-HTTP on
    ``0.0.0.0:8000/mcp`` in stateless mode — the contract required by managed
    MCP hosts such as AWS Bedrock AgentCore Runtime. ``PORT``/``HOST`` override
    the bind address (e.g. for GCP Cloud Run, which injects ``PORT``).
    """
    global _http
    http = "--http" in sys.argv or os.getenv("MCP_TRANSPORT", "").lower() in ("http", "streamable-http")
    if http:
        _http = True
        host = os.getenv("HOST", "0.0.0.0")
        mcp.settings.host = host
        if host not in ("127.0.0.1", "localhost", "::1"):
            # FastMCP chose its localhost-only Host check when it was built, before the host was known. Left on, it
            # answers 421 to every client that uses the real hostname.
            mcp.settings.transport_security = None
        mcp.settings.port = int(os.getenv("PORT", "8000"))
        mcp.settings.stateless_http = True
        # Load the dictionaries once, before the first requests can each start to.
        _check_spelling("ready")
        _get_reading_level("ready")
        mcp.run(transport="streamable-http")
    else:
        mcp.run()


if __name__ == "__main__":
    main()

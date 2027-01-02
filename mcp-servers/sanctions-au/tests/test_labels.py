"""Every tool tells a client what to call it and what it may do. Clients use these to decide whether to ask first, and the
connector directories refuse a tool without them."""

import json
import os
import subprocess
import sys

import pytest

LIST = """import asyncio, json
from sanctions_au import server
print(json.dumps({t.name: t.model_dump(by_alias=True, mode="json") for t in asyncio.run(server.mcp.list_tools())}))"""


def listed(gleif: str) -> dict[str, dict]:
    """The tools a client is offered. They are chosen when the server starts, so each choice needs its own process."""
    env = {**os.environ, "SANCTIONS_ENABLE_SCREENING": "1", "SANCTIONS_ENABLE_GLEIF": gleif}
    return json.loads(subprocess.run([sys.executable, "-c", LIST], env=env, capture_output=True, text=True, check=True).stdout)


@pytest.mark.parametrize("gleif,count", [("0", 4), ("1", 16)])
def test_every_tool_has_a_title_and_all_three_labels(gleif, count):
    tools = listed(gleif)
    assert len(tools) == count and len({t["title"] for t in tools.values()}) == count
    screening = {"screen_subject", "screen_batch", "get_record", "dataset_status"}
    for name, t in tools.items():
        a = t["annotations"]
        assert t["title"] and t["title"] != name, name
        assert (a["readOnlyHint"], a["destructiveHint"]) == (True, False), name
        assert a["openWorldHint"] is (name not in screening), name  # the GLEIF tools ask api.gleif.org

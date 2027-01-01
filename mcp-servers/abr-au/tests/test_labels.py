"""Every tool tells a client what to call it and what it may do. Clients use these to decide whether to ask first, and the
connector directories refuse a tool without them."""

import asyncio

from abr_au import server


def listed() -> dict[str, dict]:
    return {t.name: t.model_dump(by_alias=True, mode="json") for t in asyncio.run(server.mcp.list_tools())}


def test_every_tool_has_a_title_and_all_three_labels():
    titles = []
    for name, t in listed().items():
        titles.append(t["title"])
        assert t["title"] and t["title"] != name, name
        assert all(isinstance(t["annotations"][k], bool) for k in ("readOnlyHint", "destructiveHint", "openWorldHint")), name
    assert titles and len(set(titles)) == len(titles)


def test_the_labels_say_what_the_tools_do():
    labels = {n: (t["annotations"]["readOnlyHint"], t["annotations"]["destructiveHint"], t["annotations"]["openWorldHint"]) for n, t in listed().items()}
    other = {n: v for n, v in labels.items() if v != (True, False, False)}
    assert other == {
        "build_index": (False, True, True),  # downloads, and replaces the index already there
        **{n: (True, False, True) for n in ("lookup_abn", "lookup_abns", "lookup_acn", "search_names")},  # may ask ABN Lookup
    }

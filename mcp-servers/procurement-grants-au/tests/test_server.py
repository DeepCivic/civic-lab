"""The tools on the synthetic knowledge base: what each returns, and the errors a client sees."""

import asyncio

import pytest

from procurement_grants_au import server as S

TOOLS = {"find_passages", "get_passage", "ask", "glossary", "which_rules_apply", "rules_in_force", "deadline",
         "read_notice", "grant_requirements", "procurement_or_grant", "who_can_commit", "complaint_paths",
         "your_obligations", "after_award", "dataset_status", "attribution"}


def test_the_server_offers_exactly_the_planned_tools():
    tools = asyncio.run(S.mcp.list_tools())
    assert {t.name for t in tools} == TOOLS


def test_find_passages_ranks_by_words_and_filters_by_label(k):
    out = S.find_passages("report contract")
    assert out["results"][0]["id"] == "R|seg:1|0-60" and "text" not in out["results"][0]
    assert {r["id"] for r in S.find_passages("grant", process="grant")["results"]} == {"G|seg:1|0-60", "G|seg:2|0-60"}
    assert S.find_passages("grant", process="procurement")["results"] == []
    assert S.find_passages("report contract", full=True)["results"][0]["text"].startswith("An entity must")


def test_get_passage_gives_the_text_labels_terms_and_neighbours(k):
    p = S.get_passage("R|seg:1|0-60")
    assert p["text"].startswith("An entity must") and p["labels"]["function"] == "norm"
    assert p["label_rules"]["function"] == "modal" and p["reading_level"] == {"year": 8, "grade": 7.9}
    assert p["terms"][0]["definition_passages"] == ["R|seg:4|0-60"]
    assert p["neighbours"]["after"] == "R|seg:2|0-50" and p["source"]["licence"] == "CC BY 4.0"


def test_ask_returns_the_pair_that_shares_the_words_and_none_for_unrelated_words(k):
    got = S.ask("how many days to report a contract")
    assert got["pairs"][0]["id"] == "qa-report"
    assert [p["id"] for p in got["pairs"][0]["passages"]] == ["R|seg:1|0-60", "R|seg:3|0-40"]   # in the pair's order
    none = S.ask("zebra telescope")
    assert none["pairs"] == [] and none["note"]


def test_glossary_exact_then_contains_then_none(k):
    assert S.glossary("Entity")["match"] == "exact"
    assert S.glossary("Entity")["entries"][0]["text"].startswith("Entity means")
    assert S.glossary("ent")["match"] == "contains"
    assert S.glossary("zebra") == {"term": "zebra", "match": "none", "entries": []}


def test_a_guided_tool_returns_its_sets_and_the_sets_for_every_input(k):
    c = S.after_award("contract")
    assert [s["key"] for s in c["sets"]] == [{"kind": "contract"}]
    assert c["sets"][0]["qa"] == [{"id": "qa-report", "question": "How long does an entity have to report a contract?"}]
    g = S.grant_requirements(approver="minister")
    assert [s["key"] for s in g["sets"]] == [{}, {"approver": "minister"}]   # every grant's set, then the minister's
    assert [s["key"] for s in S.grant_requirements()["sets"]] == [{}]


def test_attribution_names_only_the_sources_behind_the_passages(k):
    assert [a["source"] for a in S.attribution(["G|seg:1|0-60"])["attribution"]] == ["guide"]
    assert [a["source"] for a in S.attribution()["attribution"]] == ["rules", "guide"]


def test_dataset_status_counts_what_the_file_holds(k):
    s = S.dataset_status()
    assert s["counts"]["passages"] == 7 and s["counts"]["qa_pairs"] == 2 and s["as_at"] == "2026-06-30"
    assert s["issues"]["cpr"]["id"] == "r-2026"


def test_bad_input_reaches_the_client_as_a_tool_error_not_a_crash(k):
    with pytest.raises(S.ToolError, match="no passage"):
        S.get_passage("nope")
    with pytest.raises(S.ToolError, match="no source"):
        S.find_passages("x", source="nope")
    with pytest.raises(S.ToolError, match="kind must be one of"):
        S.after_award("lease")

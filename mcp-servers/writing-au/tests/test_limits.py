"""The time a check takes grows in step with the text, whatever the text is. A hosted server answers strangers, and a check that
took far longer on some texts would let one of them hold up everyone."""

import time

import pytest

from writing_au import server
from writing_au.grammar import check_grammar
from writing_au.readability import get_reading_level
from writing_au.spelling import check_spelling


@pytest.mark.parametrize("repeated", ["a", "1", "_", "é", "a-", "a+", "1.", "a.b-", "a@b.", "a.com .b ", " ", "\n", "a's", "a-b's", ",a", "the "])
def test_repetitive_text_is_not_slow(repeated):
    text = (repeated * 40_000)[:40_000]
    for check in (lambda t: check_spelling(t, suggest_for=0), check_grammar, get_reading_level):
        started = time.perf_counter()
        check(text)
        assert time.perf_counter() - started < 4  # well under a second here; the slowest took over 30 before the limits


@pytest.mark.parametrize("joined", [
    "a" * 200 + "@example.gov.au", "a" * 60 + "." + "b" * 60 + ".gov.au", "x" * 240 + ".txt", "a.b.c.d.e.f.g.h.i.j.k.l.m.pdf",
    "https://example.gov.au/" + "a.b" * 400, "www." + "a.b" * 400,
])
def test_long_addresses_and_file_names_are_still_recognised(joined):
    text = f"See {joined} for more."
    assert check_grammar(text)["ok"] and check_spelling(text)["ok"]


def test_a_run_of_possessives_is_checked_as_one():
    assert check_spelling("cat's's's")["ok"]
    for many in (3, 3_000):  # one call for each used to run out of stack
        assert [i["word"] for i in check_spelling("zzyq" + "'s" * many)["issues"]] == ["zzyq" + "'s" * many]


def test_limiting_suggestions_still_flags_every_word():
    text = "recieve goverment recieve occured color recieve"
    full, limited = check_spelling(text), check_spelling(text, suggest_for=2)
    assert [(i["word"], i["offset"], i["category"]) for i in full["issues"]] == [(i["word"], i["offset"], i["category"]) for i in limited["issues"]]
    assert [bool(i["suggestions"]) for i in limited["issues"]] == [True, True, True, False, True, True]
    assert "note" not in full and "first 2 different" in limited["note"]
    assert "note" not in check_spelling("recieve recieve", suggest_for=1)


def test_only_hosted_text_is_limited():
    assert server._http is False
    assert server.check_grammar("word\n\n" * 20_000)["ok"] is False  # 120,000 characters, over the hosted limit

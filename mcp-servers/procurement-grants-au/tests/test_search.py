"""The lexical ranking: it finds passages by their words and stays silent on words they lack; ties are stable."""

from procurement_grants_au import search


def test_plurals_fold_and_stop_words_drop_but_modals_stay():
    assert search.tokens("The contracts must be reported") == ["contract", "must", "reported"]
    assert search.stem("business") == "business" and search.stem("bodies") == "body"


def test_a_query_finds_the_passage_with_its_words_and_not_one_without():
    ix = search.Index(["report a contract on AusTender", "keep records of grant money", "contract variations"])
    got = [i for _, i in ix.search("report contracts")]
    assert got[0] == 0 and 1 not in got
    assert ix.search("nothing here matches") == []


def test_equal_scores_keep_file_order_and_allowed_limits_the_candidates():
    ix = search.Index(["grant money", "grant money", "other"])
    assert [i for _, i in ix.search("grant")] == [0, 1]
    assert [i for _, i in ix.search("grant", allowed={1})] == [1]

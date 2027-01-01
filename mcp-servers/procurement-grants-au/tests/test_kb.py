"""Loading the knowledge base and reading its compact form back out, each both ways."""

import json

import pytest

from procurement_grants_au import kb as _kb


def test_a_kb2_file_loads_and_a_kb1_file_is_refused_with_what_to_do(kb_file):
    assert _kb.load().as_at == "2026-06-30"
    kb_file({"schema": "procurement-grants-au/kb@1", "sources": []})
    with pytest.raises(ValueError, match="kb@2.*kb@1.*PROCUREMENT_GRANTS_AU_KB"):
        _kb.load()


def test_a_missing_file_says_where_it_looked(tmp_path, monkeypatch):
    monkeypatch.setenv(_kb.ENV, str(tmp_path / "none.json"))
    _kb._load_cached.cache_clear()
    with pytest.raises(ValueError, match="no knowledge base at"):
        _kb.load()


def test_expand_fills_defaults_and_spells_out_path_and_rules(k):
    e = k.expand(k.get("R|seg:1|0-60"))
    assert (e["kind"], e["region"], e["binding"]) == ("text", "main", True)
    assert e["path"] == ["Part 7"] and e["label_rules"] == {"function": "modal", "process": "process-of-domain"}
    front = k.expand(k.get("R|seg:5|0-40"))
    assert front["region"] == "front_matter" and front["binding"] is False   # a stated value is not overwritten


def test_brief_caps_the_excerpt_and_leaves_a_short_text_whole(k):
    assert k.brief(k.get("R|seg:3|0-40"))["excerpt"] == "The reporting threshold is $5,000."
    b = k.brief(k.get("R|seg:1|0-60"), limit=20)
    assert len(b["excerpt"]) <= 20 and b["excerpt"].endswith("…")


def test_neighbours_stay_within_the_source(k):
    assert k.neighbours("R|seg:1|0-60") == {"before": None, "after": "R|seg:2|0-50"}
    assert k.neighbours("G|seg:1|0-60") == {"before": None, "after": "G|seg:2|0-60"}
    assert k.neighbours("R|seg:5|0-40")["after"] is None


def test_filters_keep_matching_passages_and_drop_the_rest(k):
    rec = k.get("G|seg:1|0-60")
    assert k.matches(rec, {"process": "grant", "audience": "applicant_or_grantee", "modality": "recommendation"})
    assert not k.matches(rec, {"process": "procurement"})
    assert not k.matches(k.get("R|seg:5|0-40"), {"binding_only": True})
    assert k.matches(k.get("R|seg:5|0-40"), {"binding_only": False, "source": "rules"})


def test_an_unknown_passage_or_source_is_a_clear_error(k):
    with pytest.raises(KeyError, match="no passage"):
        k.get("nope")
    with pytest.raises(KeyError, match="no source"):
        k.source("nope")


def test_the_bundled_file_adds_the_section_30_entities_of_1_january_2027_by_date():
    import json
    from pathlib import Path

    import procurement_grants_au
    from procurement_grants_au import compute as C
    from procurement_grants_au import kb as _kb
    bundled = _kb.KB(json.loads((Path(procurement_grants_au.__file__).parent / "data" / "kb.json").read_text(encoding="utf-8")))
    names = lambda d: {e["name"] for e in C.rules_in_force(bundled, d)["prescribed_corporate"]["entities"]}
    before, after = names("2026-12-31"), names("2027-01-01")
    assert (len(before), len(after)) == (25, 50) and before < after
    assert "National Disability Insurance Agency" in after - before


def test_the_bundled_file_holds_the_2027_supplier_payment_terms_and_who_keeps_the_earlier_ones():
    """A search still returns RMG 206's 20 days, so the new term and the rule on earlier contracts must both be there."""
    from pathlib import Path
    shipped = json.loads((Path(_kb.__file__).parent / "data" / "kb.json").read_text(encoding="utf-8"))
    text = {s: " ".join(p["text"] for p in shipped["passages"] if p["source"] == s)
            for s in ("rmg-417-part-1-practice", "rmg-417-part-4-questions")}
    assert "within the maximum payment terms of 10 business days" in text["rmg-417-part-1-practice"]
    assert "prior to 1 January 2027 will continue to operate under the previous" in text["rmg-417-part-4-questions"]
    assert "rmg-417-additional-information" not in {p["source"] for p in shipped["passages"]}, "Finance withdrew this page"


def test_the_bundled_file_holds_the_payment_card_policy_and_the_policy_note():
    from pathlib import Path
    shipped = json.loads((Path(_kb.__file__).parent / "data" / "kb.json").read_text(encoding="utf-8"))
    text = {s: " ".join(p["text"] for p in shipped["passages"] if p["source"] == s)
            for s in ("rmg-416", "procurement-policy-note-supplier-payment-terms")}
    assert "NCEs should pay via a payment card where the:" in text["rmg-416"]
    assert "new maximum payment terms of 10 business days" in text["procurement-policy-note-supplier-payment-terms"]

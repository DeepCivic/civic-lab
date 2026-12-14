"""A small synthetic knowledge base in the kb@2 shape: invented passages and figures, so the tests need no data and
no network and say nothing about what the real rules contain. test_real_kb.py runs on a real one when given."""

from __future__ import annotations

import hashlib
import json
import os

import pytest

from procurement_grants_au import kb as _kb


def _p(pid, source, text, cite, path=0, rules=0, **kw):
    return {"id": pid, "source": source, "cite": cite, "path": path, "text": text,
            "sha256": hashlib.sha256(text.encode()).hexdigest(), "anchor": {"seg_id": pid.split("|")[1], "span": [0, len(text)]},
            "label_rules": rules, **kw}


def _cit(source, cite, quote, passages):
    return {"source": source, "pinpoint": cite.split(" ", 1)[1], "provision": cite, "quote": quote, "passages": passages}


def synthetic() -> dict:
    P = [
        _p("R|seg:1|0-60", "rules", "An entity must report a contract within 30 days of entering into it.", "R 7.1",
           labels={"function": "norm", "modality": ["obligation"], "process": ["procurement"], "audience": ["citizen"],
                   "stages": ["publish_report"]}, reading_level=[8, 7.9],
           figures=[{"facet": "time_limit", "value": "P30D", "text": "30 days", "span": [35, 42], "rule": "period:deadline"}],
           terms=[{"term": "entity", "defined_in": {"source": "rules", "cite": "R 1.2"}, "spans": [[3, 9]]}]),
        _p("R|seg:2|0-50", "rules", "The procurement threshold is $50,000 for an entity.", "R 9.1",
           labels={"function": "norm", "process": ["procurement"]}),
        _p("R|seg:3|0-40", "rules", "The reporting threshold is $5,000.", "R 7.2", labels={"function": "norm"}),
        _p("R|seg:4|0-60", "rules", "Entity means a body that this Rule names in its schedule.", "R 1.2",
           labels={"function": "definition"}),
        _p("R|seg:5|0-40", "rules", "Contents and notes about the history of the Rule.", "R front matter",
           region="front_matter", binding=False, labels={"function": "metadata"}),
        _p("G|seg:1|0-60", "guide", "A grantee should keep records of how the grant money was spent.", "G § Records",
           path=1, rules=1, labels={"function": "norm", "modality": ["recommendation"], "process": ["grant"],
                                    "audience": ["applicant_or_grantee"]}),
        _p("G|seg:2|0-60", "guide", "An agency must publish a grant within 14 calendar days of the agreement.",
           "G § Publishing", path=1, rules=1, labels={"function": "norm", "process": ["grant"]}),
    ]
    sources = [
        {"id": "rules", "short": "R", "title": "The Rules", "publisher": "Commonwealth of Australia", "scope": "server",
         "licence": "CC BY 4.0", "redistributable": True, "retrieved": "2026-01-01", "passages": 5,
         "register_id": "F0000L00001", "register_in_force_from": "2025-01-01", "register_in_force_to": None},
        {"id": "guide", "short": "G", "title": "A Guide", "publisher": "Department of Examples", "scope": "promoted",
         "licence": "CC BY 4.0", "redistributable": True, "retrieved": "2026-01-02", "passages": 2},
    ]
    issue = [{"id": "r-2025", "doc": "R", "from": "2025-01-01", "to": "2025-12-31", "source": "rules"},
             {"id": "r-2026", "doc": "R", "from": "2026-01-01", "to": None, "source": "rules"}]

    def thr(fig, val, pid, quote):
        return {"unit": "AUD (GST inclusive)", "periods": [
            {"issue": i, "from": "x", "to": None, "figure": fig, "value": val, "general": True,
             "citations": [{"source": "rules", "cite": "R 9.1", "quote": quote, "passages": [pid]}]} for i in ("r-2025", "r-2026")]}

    params = {
        "procurement_threshold.small.other": thr("$50,000", 50000, "R|seg:2|0-50", "The procurement threshold is $50,000"),
        "procurement_threshold.small.construction": thr("$50,000", 50000, "R|seg:2|0-50", "The procurement threshold is $50,000"),
        "reporting_threshold.small.other": thr("$5,000", 5000, "R|seg:3|0-40", "The reporting threshold is $5,000."),
        "reporting_threshold.small.construction": thr("$5,000", 5000, "R|seg:3|0-40", "The reporting threshold is $5,000."),
        "procurement_threshold.big.other": thr("$50,000", 50000, "R|seg:2|0-50", "The procurement threshold is $50,000"),
        "procurement_threshold.big.construction": thr("$50,000", 50000, "R|seg:2|0-50", "The procurement threshold is $50,000"),
        "reporting_threshold.big.other": thr("$5,000", 5000, "R|seg:3|0-40", "The reporting threshold is $5,000."),
        "reporting_threshold.big.construction": thr("$5,000", 5000, "R|seg:3|0-40", "The reporting threshold is $5,000."),
        "reporting_deadline.austender_contract": {"unit": "ISO 8601 duration", "periods": [
            {"issue": "r-2026", "figure": "30 days", "value": "P30D",
             "citations": [{"source": "rules", "cite": "R 7.1", "quote": "within 30 days", "passages": ["R|seg:1|0-60"]}]}]},
        "reporting_deadline.grantconnect_grant": {"unit": "ISO 8601 duration", "periods": [
            {"issue": "g-2024", "figure": "14 calendar days", "value": "P14D",
             "citations": [{"source": "guide", "cite": "G § Publishing", "quote": "within 14 calendar days",
                            "passages": ["G|seg:2|0-60"]}]}]},
    }
    bc = [_cit("rules", "R 1.2", "Entity means a body", ["R|seg:4|0-60"])]
    binding = {"about": "x", "buyer_types": [
        {"id": "non_corporate", "label": "A small body", "bound": "yes", "profile": "small",
         "divisions": {"division_1": "always", "division_2": "at or above"}, "explanation": "Bound always.", "citations": bc},
        {"id": "prescribed_corporate", "label": "A big body", "bound": "yes, at or above the procurement threshold",
         "profile": "big", "divisions": {"division_1": "at or above", "division_2": "at or above"},
         "explanation": "Bound at the threshold.", "citations": bc},
        {"id": "not_commonwealth", "label": "Not ours", "bound": "no", "explanation": "Not bound.", "citations": bc}],
        "exceptions": [{"id": "appendix_a", "label": "Exemptions", "explanation": "Listed, not decided.", "citations": bc}],
        "identifying_the_buyer": {"explanation": "x", "citations": bc}}
    thresholds = {"about": "x", "issue": "r-2026", "valuation": [{"id": "gst_inclusive", "rule": "Values include GST."}],
                  "categories": {}, "profiles": {
                      "small": {"procurement_threshold": {}, "reporting_threshold": {}, "below_threshold": []},
                      "big": {"procurement_threshold": {}, "reporting_threshold": {}, "below_threshold": []}}}
    return {
        "schema": _kb.SCHEMA, "as_at": "2026-06-30",
        "about": {"defaults": {"kind": "text", "region": "main", "binding": True}, "labels": "x"},
        "paths": [["Part 7"], ["Records"]],
        "label_rule_sets": [{"function": "modal", "process": "process-of-domain"}, {"function": "modal"}],
        "sources": sources,
        "attribution": [{"source": "rules", "title": "The Rules", "wording": "Sourced from a register at 2026-01-01.",
                         "licence": "CC BY 4.0", "licence_url": "https://creativecommons.org/licenses/by/4.0/"},
                        {"source": "guide", "title": "A Guide", "wording": "A Guide, Department of Examples",
                         "licence": "CC BY 4.0", "licence_url": "https://creativecommons.org/licenses/by/4.0/"}],
        "passages": P,
        "qa": [{"id": "qa-report", "question": "How long does an entity have to report a contract?", "tools": ["ask"],
                "answer": ["R|seg:1|0-60", "R|seg:3|0-40"], "fields": {"time_limit": "30 days"},
                "reading_level": {"year": 6, "grade": 5.5}, "review": {"state": "reviewed", "by": "owner", "date": "2026-01-03"}},
               {"id": "qa-records", "question": "Does a grantee need to keep records?", "tools": ["after_award"],
                "answer": ["G|seg:1|0-60"], "fields": {}, "reading_level": {"year": 5, "grade": 4.0},
                "review": {"state": "reviewed", "by": "owner", "date": "2026-01-03"}}],
        "topics": {
            "after_award": {"inputs": {"kind": ["contract", "grant"]}, "sets": [
                {"key": {"kind": "contract"}, "groups": {"reporting": ["R|seg:1|0-60"]}, "qa": ["qa-report"]},
                {"key": {"kind": "grant"}, "groups": {"reporting": ["G|seg:2|0-60"], "records": ["G|seg:1|0-60"]},
                 "qa": ["qa-records"]}]},
            "grant_requirements": {"inputs": {"selection": ["open_competitive", "targeted_competitive",
                                                            "non_competitive", "one_off_ad_hoc"],
                                              "approver": ["official", "minister"]}, "sets": [
                {"key": {}, "groups": {"every_grant": ["G|seg:2|0-60"]}, "qa": []},
                {"key": {"approver": "minister"}, "groups": {"minister": ["G|seg:1|0-60"]}, "qa": []}]}},
        "parameters": {"issues": {"cpr": issue, "cgrg": [{"id": "g-2024", "doc": "G", "from": "2024-01-01", "to": None,
                                                         "source": "guide"}]}, "parameters": params},
        "entities": {"prescribed_corporate": {"source": "rules", "pinpoint": "s 30", "entities": [{"item": "1", "name": "Big Body"}]},
                     "listed": {"source": "rules", "pinpoint": "Sch 1", "entities": [
                         {"clause": "2", "name": "Old Office", "in_force_from": None, "in_force_to": "2026-03-01", "source": "rules",
                          "repealed_by": "amend-1"},
                         {"clause": "3", "name": "Standing Office", "in_force_from": None, "in_force_to": None, "source": "rules"},
                         {"clause": "4", "name": "New Agency", "in_force_from": "2027-01-01", "in_force_to": None, "source": "amend-2"}]}},
        "glossary": [{"term": "entity", "source": "rules", "cite": "R 1.2", "passage": "R|seg:4|0-60"}],
        "binding": binding, "thresholds": thresholds,
    }


@pytest.fixture()
def kb_file(tmp_path, monkeypatch):
    def write(data: dict | None = None):
        p = tmp_path / "kb.json"
        p.write_text(json.dumps(data if data is not None else synthetic()), encoding="utf-8")
        monkeypatch.setenv(_kb.ENV, str(p))
        _kb._load_cached.cache_clear()
        return p
    write()
    yield write
    _kb._load_cached.cache_clear()


@pytest.fixture()
def k(kb_file):
    return _kb.load()


REAL = os.environ.get("PROCUREMENT_GRANTS_AU_REAL_KB")

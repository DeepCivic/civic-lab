"""The computed tools on the synthetic knowledge base: each comparison both ways, and every refusal."""

import pytest

from procurement_grants_au import compute as C


def test_a_body_bound_always_has_division_1_below_the_threshold_and_division_2_from_it(k):
    below = C.which_rules_apply(k, "non_corporate", 49999, "other", "2026-02-01")
    assert below["cprs_apply"] and below["division_1_applies"] and not below["division_2_applies"]
    at = C.which_rules_apply(k, "non_corporate", 50000, "other", "2026-02-01")
    assert at["division_2_applies"] and at["procurement_threshold"]["citations"][0]["passages"] == ["R|seg:2|0-50"]


def test_a_body_bound_at_the_threshold_is_not_bound_below_it(k):
    assert not C.which_rules_apply(k, "prescribed_corporate", 49999, "other", "2026-02-01")["cprs_apply"]
    assert C.which_rules_apply(k, "prescribed_corporate", 50000, "other", "2026-02-01")["cprs_apply"]


def test_an_unbound_body_gets_its_explanation_and_no_thresholds(k):
    out = C.which_rules_apply(k, "not_commonwealth", 1e9, "other", None)
    assert out["cprs_apply"] is False and "procurement_threshold" not in out and out["date"] == "2026-06-30"


def test_reporting_is_a_duty_from_the_reporting_threshold_with_its_time_limit(k):
    duties = C.which_rules_apply(k, "non_corporate", 5000, "other", "2026-02-01")["duties"]
    assert duties[0]["time_limit"]["figure"] == "30 days"
    assert C.which_rules_apply(k, "non_corporate", 4999, "other", "2026-02-01")["duties"] == []


def test_the_issue_follows_the_date_and_a_date_before_any_issue_is_refused(k):
    assert C.which_rules_apply(k, "non_corporate", 1, "other", "2025-06-01")["cpr_issue"]["id"] == "r-2025"
    assert C.which_rules_apply(k, "non_corporate", 1, "other", "2026-06-01")["cpr_issue"]["id"] == "r-2026"
    with pytest.raises(ValueError, match="no issue of the CPRs"):
        C.which_rules_apply(k, "non_corporate", 1, "other", "2020-01-01")


def test_bad_inputs_and_an_unknown_bound_value_are_refused(k):
    for bt, v, cat, d, msg in [("martian", 1, "other", None, "buyer_type"), ("non_corporate", -1, "other", None, "zero"),
                               ("non_corporate", 1, "roads", None, "category"), ("non_corporate", 1, "other", "1/1/26", "YYYY")]:
        with pytest.raises(ValueError, match=msg):
            C.which_rules_apply(k, bt, v, cat, d)
    k.binding["buyer_types"][0]["bound"] = "sometimes"
    with pytest.raises(ValueError, match="does not know how to read"):
        C.which_rules_apply(k, "non_corporate", 1, "other", None)
    k.binding["buyer_types"][0]["bound"] = "yes"


def test_listed_entities_follow_their_dates(k):
    def names(d):
        return [e["name"] for e in C.rules_in_force(k, d)["listed_entities"]["entities"]]
    assert names("2026-02-28") == ["Old Office", "Standing Office"]
    assert names("2026-03-01") == ["Standing Office"]                     # repealed from that day
    assert names("2027-01-01") == ["Standing Office", "New Agency"]       # inserted from that day
    later = C.rules_in_force(k, "2026-02-28")["listed_entities"]["changes_after_this_date"]
    assert {e["name"] for e in later} == {"Old Office", "New Agency"}


def test_a_deadline_falls_the_stated_number_of_days_after_the_event(k):
    out = C.deadline(k, "contract_entered", "2026-02-20")
    assert out["falls_on"] == "2026-03-22" and out["time_limit"]["days"] == 30
    assert C.deadline(k, "grant_agreement_effective", "2026-02-20")["falls_on"] == "2026-03-06"


def test_a_deadline_is_refused_for_an_unknown_event_or_a_date_no_issue_covers(k):
    with pytest.raises(ValueError, match="event must be one of"):
        C.deadline(k, "lunch", "2026-01-01")
    with pytest.raises(ValueError, match="no issue"):
        C.deadline(k, "contract_entered", "2020-01-01")
    with pytest.raises(ValueError, match="holds no"):
        C.deadline(k, "contract_entered", "2025-06-01")          # the synthetic r-2025 has no reporting limit

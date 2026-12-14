"""On a real kb@2 when one is given (PROCUREMENT_GRANTS_AU_REAL_KB), skipped otherwise: the server's fixed choices
(enumerations, the binding table's readings, the events) cover what the real file holds, and known figures come back
as the rules state them."""

import json
import os
from pathlib import Path
from typing import get_args

import pytest

from procurement_grants_au import compute as C
from procurement_grants_au import kb as _kb
from procurement_grants_au import server as S

REAL = os.environ.get("PROCUREMENT_GRANTS_AU_REAL_KB")
pytestmark = pytest.mark.skipif(not REAL or not Path(REAL).is_file(), reason="PROCUREMENT_GRANTS_AU_REAL_KB not set")


@pytest.fixture(scope="module")
def real():
    return _kb.KB(json.loads(Path(REAL).read_text(encoding="utf-8")))


def test_the_label_enumerations_cover_every_label_the_file_uses(real):
    seen = {"process": set(), "audience": set(), "stages": set(), "modality": set(), "function": set()}
    for p in real.passages:
        for key, v in p.get("labels", {}).items():
            if key in seen:
                seen[key] |= set(v if isinstance(v, list) else [v])
    for key, lit in (("process", S.Process), ("audience", S.Audience), ("stages", S.Stage), ("modality", S.Modality),
                     ("function", S.Function)):
        assert seen[key] <= set(get_args(lit)), key


def test_the_guided_tools_inputs_and_buyer_types_match_the_file(real):
    assert set(real.topics) == {"read_notice", "grant_requirements", "procurement_or_grant", "who_can_commit",
                                "complaint_paths", "your_obligations", "after_award"}
    assert {b["id"] for b in real.binding["buyer_types"]} == set(get_args(S.BuyerType))
    assert {b["bound"] for b in real.binding["buyer_types"]} <= set(C.BOUND)
    assert all(e["limit"] in real.parameters for e in C.EVENTS.values())


def test_known_figures_come_back_as_the_rules_state_them(real):
    nce = C.which_rules_apply(real, "non_corporate", 125000, "other", "2026-01-15")
    assert nce["cpr_issue"]["id"] == "cpr-2025" and nce["procurement_threshold"]["figure"] == "$125,000"
    assert nce["division_2_applies"] and nce["procurement_threshold"]["citations"][0]["passages"]
    old = C.which_rules_apply(real, "non_corporate", 100000, "other", "2025-01-15")
    assert old["cpr_issue"]["id"] == "cpr-2024" and old["procurement_threshold"]["figure"] == "$80,000"
    assert C.deadline(real, "contract_entered", "2026-01-15")["time_limit"]["figure"] == "42 days"
    assert C.deadline(real, "grant_agreement_effective", "2026-01-15")["time_limit"]["figure"] == "twenty-one calendar days"

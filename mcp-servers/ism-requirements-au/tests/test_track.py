import csv
import io

import pytest
import yaml

from ism_requirements_au import annex as A
from ism_requirements_au import kb as K
from ism_requirements_au import server
from ism_requirements_au import track as T
from ism_requirements_au.server import ToolError


def manifest_for(project, controls):
    (project / ".ism").mkdir(exist_ok=True)
    m = {"ism_release": "2026.09", "scope": {"classification": "PROTECTED", "e8_target": "ML2"}, "controls": controls}
    (project / ".ism/controls.yaml").write_text(yaml.safe_dump(m), encoding="utf-8")


def good_entry(cid="ISM-2154", **kw):
    e = {"id": cid, "text_sha256": T.text_sha256(K.load().control(cid)["statement"]), "status": "implemented", "fidelity": "direct",
         "mechanism": {"kind": "ci", "ref": ".github/workflows/ci.yml"}, "evidence": ["requirements.txt"]}
    return {**e, **kw}


def test_plan_entry_roundtrip():
    p = T.plan(K.load(), "PROTECTED", "ML2", ["Identity services"])
    m = T.parse(p["yaml"])
    assert m["ism_release"] == K.load().release and m["scope"]["essentials_domains"] == ["Identity services"] and m["controls"]
    assert all(c["text_sha256"] == T.text_sha256(K.load().control(c["id"])["statement"]) for c in m["controls"])
    e = T.entry(K.load(), "ism-2154", "implemented", "ci", ".github/workflows/ci.yml", ["requirements.txt"], "direct")
    assert not e["warnings"] and yaml.safe_load(e["yaml"])[0]["id"] == "ISM-2154"
    assert T.entry(K.load(), "ISM-2154", "implemented", fidelity="direct")["warnings"]
    with pytest.raises(ValueError):
        T.entry(K.load(), "ISM-9999", "planned")
    with pytest.raises(ValueError):
        T.entry(K.load(), "ISM-2154", "done")


def test_verify_ok_and_errors(clean_repo, tmp_path):
    import shutil

    proj = tmp_path / "p"
    shutil.copytree(clean_repo, proj)
    manifest_for(proj, [good_entry()])
    assert T.verify(K.load(), proj)["ok"]
    manifest_for(proj, [good_entry(text_sha256="0" * 64), good_entry("ISM-0400", evidence=["nope.txt"], fidelity="supporting"),
                        {"id": "ISM-9999", "status": "planned"}, good_entry(fidelity="direct", mechanism={"kind": "ci", "ref": ""})])
    r = T.verify(K.load(), proj)
    text = "\n".join(r["errors"])
    assert not r["ok"] and "text_sha256" in text and "does not exist" in text and "not a control" in text and "without a mechanism" in text and "duplicate" in text


def test_verify_markers_and_strict(clean_repo, tmp_path):
    import shutil

    proj = tmp_path / "p"
    shutil.copytree(clean_repo, proj)
    (proj / "code.py").write_text("# ism: ISM-0400\n", encoding="utf-8")
    manifest_for(proj, [good_entry()])
    assert "no manifest entry" in "\n".join(T.verify(K.load(), proj)["errors"])
    manifest_for(proj, [good_entry(), good_entry("ISM-0400")])
    assert T.verify(K.load(), proj)["ok"]
    assert any("strict" in e for e in T.verify(K.load(), proj, strict=True)["errors"])
    assert not T.verify(K.load(), tmp_path / "empty")["ok"]


def test_verify_is_deterministic(clean_repo, tmp_path):
    import shutil

    proj = tmp_path / "p"
    shutil.copytree(clean_repo, proj)
    manifest_for(proj, [good_entry(), good_entry("ISM-0400", status="partial", fidelity="supporting")])
    assert T.verify(K.load(), proj) == T.verify(K.load(), proj)


def test_evidence_cannot_escape_project(clean_repo, tmp_path):
    import shutil

    proj = tmp_path / "p"
    shutil.copytree(clean_repo, proj)
    manifest_for(proj, [good_entry(evidence=["../../etc/passwd"])])
    assert "escapes" in "\n".join(T.verify(K.load(), proj)["errors"])


def test_gaps_and_impact():
    kb = K.load()
    changed = good_entry("ISM-2154", text_sha256="1" * 64, reviewed_against="2026.06")
    m = {"scope": {"classification": "PROTECTED"}, "controls": [changed, good_entry("ISM-0400", status="implemented", mechanism={"kind": "ci", "ref": ""}, evidence=[], fidelity="supporting")]}
    g = T.gaps(kb, m)
    assert any(x["id"] == "ISM-0400" for x in g["weak_entries"]) and g["undeclared_rule_controls"] and g["applicable_not_declared"] > 100
    i = T.impact(kb, m)
    assert i["changed"] and i["changed"][0]["id"] == "ISM-2154"
    with pytest.raises(ValueError):
        T.gaps(kb, {"controls": []})


def test_annex_schema_and_draft():
    s = A.schema()
    assert len(s["controls_sheet_columns"]) == 17 and "Not Assessed" in s["value_lists"]["Assessment Outcome"]
    m = {"scope": {"classification": "PROTECTED", "e8_target": "ML2"}, "controls": [
        good_entry("ISM-2154", responsibility="System Owner", source="Self-Implemented"),
        good_entry("ISM-0400", status="partial", note="staging not yet separate"),
        good_entry("ISM-1730", status="not_applicable")]}
    d = A.draft(K.load(), m)
    rows = {r["Identifier"]: r for r in csv.DictReader(io.StringIO(d["csv"]))}
    assert rows["ISM-2154"]["Implementation Status"] == "Implemented" and rows["ISM-2154"]["Responsibility"] == "System Owner"
    assert rows["ISM-0400"]["Implementation Status"] == "Not Determined" and "partial" in rows["ISM-0400"]["Assessment Comments"]
    assert rows["ISM-1730"]["Implementation Status"] == "Not Applicable"
    assert {r["Assessment Outcome"] for r in rows.values()} == {"Not Assessed"}
    assert set(rows["ISM-2054"].values()) - {"ISM-2054", "Not Determined", "Not Assessed", ""} == set()
    assert "ISM-0027" in rows and d["template"].startswith("Identifying columns")
    assert "Assessment Comments" not in A.draft(K.load(), m, include_comments=False, fmt="json")["columns"]
    assert len(A.draft(K.load(), m, sections=["Software development fundamentals"])["csv"].splitlines()) < len(d["csv"].splitlines())
    assert A.draft(K.load(), m, sheet="principles")["rows"] == 49


def test_tracking_tools_over_mcp(clean_repo, tmp_path):
    import shutil

    proj = tmp_path / "p"
    shutil.copytree(clean_repo, proj)
    manifest_for(proj, [good_entry()])
    assert server.track_impact(project=str(proj))["changed"] == []
    assert server.track_gaps(project=str(proj))["undeclared_rule_controls"]
    assert server.draft_ssp_annex(project=str(proj))["tracked"] == 1
    assert "verify" in server.track_ci()["yaml"] and server.ssp_annex_xlsx_instructions()
    with pytest.raises(ToolError):
        server.track_gaps(project=str(tmp_path / "nowhere"))
    with pytest.raises(ToolError):
        server.track_gaps(manifest_yaml="- not a mapping")


def test_malformed_manifest_is_an_error_not_a_crash(clean_repo, tmp_path):
    import shutil

    proj = tmp_path / "p"
    shutil.copytree(clean_repo, proj)
    (proj / ".ism").mkdir()
    (proj / ".ism/controls.yaml").write_text("ism_release: '2026.09'\nscope: {classification: PROTECTED}\ncontrols:\n  - ISM-0041\n", encoding="utf-8")
    r = T.verify(K.load(), proj)
    assert not r["ok"] and "controls[0] must be a mapping" in r["errors"][0]
    for tool in (server.track_gaps, server.track_impact, server.draft_ssp_annex):
        with pytest.raises(ToolError):
            tool(project=str(proj))
    with pytest.raises(ToolError):
        server.track_gaps(manifest_yaml="scope: PROTECTED\ncontrols: []\n")


@pytest.mark.parametrize("field,value,ok", [
    ("mechanism", "ci.yml", False), ("mechanism", ["ci.yml"], False), ("mechanism", 5, False),
    ("evidence", "requirements.txt", False), ("evidence", 5, False), ("evidence", {"path": "requirements.txt"}, False),
    ("mechanism", {"kind": "ci", "ref": ".github/workflows/ci.yml"}, True), ("evidence", ["requirements.txt"], True),
    ("evidence", None, True),
])
def test_wrongly_shaped_entry_fields_are_named(clean_repo, tmp_path, field, value, ok):
    import shutil

    proj = tmp_path / "p"
    shutil.copytree(clean_repo, proj)
    manifest_for(proj, [good_entry(**{field: value})])
    errors = T.verify(K.load(), proj)["errors"]
    if ok:
        assert errors == []
    else:
        assert len(errors) == 1 and errors[0].startswith(f"controls[0] ISM-2154: '{field}' must be a ")
        with pytest.raises(ToolError):
            server.track_gaps(project=str(proj))


def test_gaps_reads_ids_and_classifications_that_are_not_text():
    m = T.parse("scope: {classification: PROTECTED}\ncontrols:\n  - id: 2154\n  - id:\n")
    assert T.gaps(K.load(), m)["applicable_not_declared"] > 0
    with pytest.raises(ValueError, match="unknown classification"):
        T.gaps(K.load(), T.parse("scope: {classification: 5}\ncontrols: []\n"))


def test_phase_is_validated(clean_repo, tmp_path):
    import shutil

    with pytest.raises(ValueError):
        T.entry(K.load(), "ISM-2154", "planned", phase="banana")
    proj = tmp_path / "p"
    shutil.copytree(clean_repo, proj)
    manifest_for(proj, [good_entry(phase="banana")])
    assert any("phase must be one of" in e for e in T.verify(K.load(), proj)["errors"])


def test_ci_workflow_does_not_assume_pypi():
    run = next(ln for ln in server.track_ci()["yaml"].splitlines() if "verify" in ln and "run:" in ln)
    assert "git+https://github.com/DeepCivic/civic-lab#subdirectory=mcp-servers/ism-requirements-au" in run


@pytest.mark.parametrize("value,ok", [("ML1", True), ("ML2", True), ("none", True), (None, True), ("ml2", False), ("ML4", False), (2, False)])
def test_an_unknown_e8_target_is_an_error(clean_repo, tmp_path, value, ok):
    import shutil

    proj = tmp_path / "p"
    shutil.copytree(clean_repo, proj)
    manifest_for(proj, [good_entry()])
    m = yaml.safe_load((proj / ".ism/controls.yaml").read_text(encoding="utf-8"))
    m["scope"]["e8_target"] = value
    (proj / ".ism/controls.yaml").write_text(yaml.safe_dump(m), encoding="utf-8")
    errors = [e for e in T.verify(K.load(), proj)["errors"] if "e8_target" in e]
    if ok:
        assert errors == [] and server.track_gaps(project=str(proj))
    else:
        assert len(errors) == 1 and "ML1, ML2, ML3, none" in errors[0]
        for tool in (server.track_gaps, server.draft_ssp_annex):
            with pytest.raises(ToolError, match="e8_target"):
                tool(project=str(proj))


def test_yaml_aliases_work_but_cannot_describe_a_manifest_too_big_to_hold():
    shared = "scope: {classification: PROTECTED}\ncontrols:\n- &first {id: ISM-0041, status: planned, evidence: &docs [docs/ssp.md]}\n- {id: ISM-1504, status: planned, evidence: *docs}\n"
    assert T.parse(shared)["controls"][1]["evidence"] == ["docs/ssp.md"]
    # Each line repeats the one before nine times, so these few hundred bytes describe over three billion items.
    bomb = "a0: &a0 [x]\n" + "".join(f"a{i}: &a{i} [{','.join([f'*a{i - 1}'] * 9)}]\n" for i in range(1, 11))
    for text in (bomb + "controls: *a10\n", bomb + "controls: [{id: ISM-0041, note: *a10}]\n", "a: &a [*a]\n", "a: !!pairs &a [b: *a]\n"):
        with pytest.raises(ToolError, match="too large"):
            server.track_gaps(manifest_yaml=text)

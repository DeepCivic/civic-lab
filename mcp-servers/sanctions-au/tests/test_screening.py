import datetime as dt
import json
import socket

import pytest
from conftest import dfat_row, make_xlsx

from sanctions_au import dfat, store
from sanctions_au.match import TIER_EXACT, TIER_SIMILAR, Query, make_name, romanised
from sanctions_au.service import MAX_BATCH, MAX_HOSTED_NAMES, Screener, Subject


def screen(root, sources="all", **subject):
    return Screener(root).screen(Subject(**subject), sources)


def top(result, source="dfat"):
    return result[source]["matches"][0]


def test_name_alone_never_reaches_high(root):
    m = top(screen(root, name="Kellan Dresdorf"))
    assert m["record"]["name"] == "Kellan DRESDORF" and m["confidence"] == "medium"
    assert m["matched_on"][0]["method"].startswith("same name")


def test_corroboration_raises_and_a_conflict_lowers(root):
    agree = top(screen(root, name="Kellan Dresdorf", date_of_birth="1971-06-02", country="Freedonia"))
    assert agree["confidence"] == "high" and {e["field"] for e in agree["matched_on"]} >= {"name", "date_of_birth", "country"}
    clash = top(screen(root, name="Kellan Dresdorf", date_of_birth="1990"))
    assert clash["confidence"] == "low" and "birth year 1990" in clash["conflicts"][0]
    wrong_country = top(screen(root, name="Kellan Dresdorf", country="Ruritania"))
    assert wrong_country["confidence"] == "low" and "Freedonia" in wrong_country["conflicts"][0]


@pytest.mark.parametrize("name, method", [
    ("Dresdorf Kellan", "different order"),
    ("KELLAN  dresdorf!", "ignoring case"),
    ("Kel Dresdorff", "ignoring case"),          # the listed alias, exactly
    ("Келлан Дрездорф", "ignoring case"),         # original script
    ("Orlov Maritime Holdings Pty Ltd", "company-type words"),
    ("Kellen Dresdorf", "similar spelling"),
])
def test_name_tiers_say_why(root, name, method):
    assert method in top(screen(root, name=name))["matched_on"][0]["method"]


@pytest.mark.parametrize("name, found", [
    ("Dresdorf", True), ("KELLAN", True), ("Дрездорф", True),
    ("Dres", False), ("Dresdorfer", False),              # whole words only
    ("Dresdorf Plumbing", False), ("Mary Dresdorf", False),  # a longer name still needs every word
])
def test_one_word_finds_longer_names(root, name, found):
    r = screen(root, "dfat", name=name)["dfat"]
    assert r["status"] == ("potential_match" if found else "no_match")
    if found:
        assert r["matches"][0]["confidence"] == "low" and "one word" in r["matches"][0]["matched_on"][0]["method"]


def test_one_word_is_not_enough_the_other_way_round():
    listed = make_name("1", "name", "BULL")
    assert Query("David Bull").compare(listed) is None
    assert Query("Bull").compare(listed)[0] == TIER_EXACT
    assert Query("Ltd").compare(make_name("2", "name", "Orlov Maritime Holdings Ltd")) is None


@pytest.mark.parametrize("name, listed", [
    ("Sergey Dresdorf", "Sergei Viktorovich DRESDORF"), ("Dresdorf, Sergey", "Sergei Viktorovich DRESDORF"),
    ("Evgeny Vennov", "Yevgeniy Pavlovich VENNOV"), ("Dmitri Vennov", "Dmitry Pavlovich VENNOV"),
    ("Ramzan Vennyrov", "Ramzan Pavlovich VENNIROV"), ("Haled Quillani", "Khaled Omar AL-QUILANI"),
    ("Sergei Pavlovich Vennov", "Sergey VENNOV"),   # the listed name is the shorter one
])
def test_another_romanised_spelling_is_found_without_the_middle_name(name, listed):
    tier, method = Query(name).compare(make_name("1", "name", listed))
    assert tier == TIER_SIMILAR and "romanised spelling" in method


@pytest.mark.parametrize("name, listed", [
    ("Sergei Vennikov", "Sergei Viktorovich VENNOV"), ("Dmitry Vennovkin", "Dmitri Pavlovich VENNOV"),  # a longer surname
    ("Sergey Plumtree", "Sergei Viktorovich VENNOV"),     # one word in common
    ("Imran Khan", "Imran Quill HAN"),                    # too short to lose a letter
    ("Viktor Green", "Viktor Pavlovich GRIN"),            # vowels are not merged
    ("Sergei Sergey", "Sergei Viktorovich VENNOV"),       # one word spelt twice is still one word
])
def test_a_different_name_that_looks_alike_is_not_a_romanised_spelling(name, listed):
    assert Query(name).compare(make_name("1", "name", listed)) is None


def test_romanised_leaves_short_and_non_latin_words_alone():
    assert [romanised(w) for w in ("khan", "lee", "sky", "сергей", "ab12")] == ["khan", "lee", "sky", "сергей", "ab12"]
    assert romanised("sergey") == romanised("sergei")


def test_a_romanised_spelling_stays_low_on_the_name_alone(root, tmp_path):
    from conftest import DFAT_ROWS, dfat_row, make_xlsx
    from sanctions_au import dfat
    x = make_xlsx(tmp_path / "rom.xlsx", [*DFAT_ROWS, dfat_row(9, "Sergei Viktorovich VENNOV", **{"Date of Birth": "1950"})])
    store.commit("dfat", x, dfat.parse(x)[0], {}, root=root, at=store.now() + dt.timedelta(seconds=5))
    assert top(screen(root, "dfat", name="Sergey Vennov"))["confidence"] == "low"
    assert top(screen(root, "dfat", name="Sergey Vennov", date_of_birth="1950"))["confidence"] == "medium"


def test_one_word_also_searches_the_abf_register(root):
    assert top(screen(root, "abf", name="Quillfeather"), "abf")["confidence"] == "low"


def test_one_word_matches_are_listed_after_fuller_ones(root):
    fuller, one_word = ({"record_id": i, "confidence": "low", "record": {"name": n}} for i, n in (("1", "Zed"), ("2", "Abe")))
    out = Screener(root)._finish([one_word, fuller], [], {"2"})
    assert [m["record_id"] for m in out["matches"]] == ["1", "2"]


def test_inputs_too_short_to_compare_are_reported(root):
    r = screen(root, name="Nobody Listed", identifier="AB12", imo="12345", aliases=["Xi"], abn="123", acn="45")
    assert r["dfat"]["status"] == "no_match" and set(r["dfat"]["not_used"]) == {"identifier", "imo", "aliases", "abn", "acn"}
    assert r["abf"]["status"] == "no_match" and set(r["abf"]["not_used"]) == {"identifier", "imo", "aliases", "abn", "acn"}
    used = screen(root, name="Nobody Listed", identifier="AB1234", imo="1234567", abn="33 000 000 000")
    assert used["dfat"]["not_used"] == ["abn"] and "abn" not in used["abf"]["not_used"]


def test_a_name_too_short_to_compare_is_never_no_match(root):
    r = screen(root, "dfat", name="Xi", identifier="ZZ 7654321")
    assert r["dfat"]["status"] == "insufficient_information" and r["dfat"]["not_used"] == ["name"]
    assert r["overall"] == "incomplete"
    # The identifier can still settle it.
    assert screen(root, "dfat", name="Xi", identifier="FX 1234567")["dfat"]["status"] == "potential_match"


def test_unrecognised_batch_fields_are_reported_not_dropped(root):
    out = Screener(root).screen_many([Subject(name="Kellan Dresdorf", dob="1990"), Subject(name="Nobody Listed")])
    first, second = out["results"]
    assert first["unrecognised_fields"] == ["dob"] and "dob" not in first["subject"]
    assert "unrecognised_fields" not in second
    assert any("not recognised" in w and "dob" in w for w in out["warnings"])
    clean = Screener(root).screen_many([Subject(name="Nobody Listed", date_of_birth="1990")])
    assert not any("not recognised" in w for w in clean["warnings"])


def test_an_alias_is_screened_as_a_name(root):
    assert screen(root, name="Somebody Else", aliases=["Kellan Dresdorf"])["dfat"]["status"] == "potential_match"


def test_identifiers_are_decisive_and_a_renamed_vessel_stays_medium(root):
    vessel = top(screen(root, name="Renamed Vessel", imo="9999991", subject_type="vessel"))
    assert vessel["confidence"] == "medium" and "name supplied does not match" in vessel["conflicts"][0]
    assert top(screen(root, imo="9999991"))["confidence"] == "high"
    passport = top(screen(root, identifier="FX 1234567"))
    assert passport["record"]["name"] == "Kellan DRESDORF" and passport["confidence"] == "high"


def test_subject_type_narrows_dfat(root):
    assert screen(root, name="Kellan Dresdorf", subject_type="organisation")["dfat"]["status"] == "no_match"
    assert screen(root, name="Kellan Dresdorf", subject_type="individual")["dfat"]["status"] == "potential_match"


def test_abf_matches_by_name_abn_and_flags_pending_review(root):
    by_name = screen(root, "abf", name="Brackenridge Hospitality")
    m = top(by_name, "abf")
    assert m["record"]["pending_review"] and any("Tribunal" in n for n in m["notes"])
    by_abn = top(screen(root, "abf", name="Quillfeather Staffing", abn="11 000 000 000"), "abf")
    assert by_abn["confidence"] == "high"
    trading = top(screen(root, "abf", name="QF Staffing"), "abf")
    assert "trading name" in trading["matched_on"][0]["method"]
    conflict = top(screen(root, "abf", name="Quillfeather Staffing", abn="99 000 000 000"), "abf")
    assert conflict["confidence"] == "low" and "differs" in conflict["conflicts"][0]


def test_abf_date_range_and_undated_records(root):
    assert screen(root, "abf", name="Quillfeather Staffing", sanctioned_from="2021-01-01")["abf"]["status"] == "no_match"
    undated = top(screen(root, "abf", name="Dresdorf Kellan", sanctioned_from="2021-01-01"), "abf")
    assert any("no sanction date" in n for n in undated["notes"])
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        screen(root, name="x y z", sanctioned_from="last year")


def test_abf_nine_digit_register_value_is_only_a_corroborating_acn_hit(root):
    m = top(screen(root, "abf", acn="123 456 780"), "abf")
    assert m["record"]["name"] == "Nine Digit Holdings Pty Ltd" and "probably an ACN" in m["matched_on"][0]["method"]
    assert m["confidence"] == "medium"


def test_combined_result_separates_the_sources(root):
    r = screen(root, name="Kellan Dresdorf")
    assert r["dfat"]["status"] == "potential_match" and r["abf"]["status"] == "potential_match"
    assert r["overall"] == "potential_match" and r["dfat"]["dataset_version"].startswith("dfat:")
    clear = screen(root, name="Nobody Atall Known")
    assert clear["overall"] == "no_match" and clear["dfat"]["matches"] == [] == clear["abf"]["matches"]


def test_insufficient_information_and_not_applicable(root):
    r = screen(root, name="Al")
    assert r["dfat"]["status"] == r["abf"]["status"] == "insufficient_information" and r["overall"] == "incomplete"
    only_imo = screen(root, imo="9999991")
    assert only_imo["abf"]["status"] == "insufficient_information"
    assert screen(root, name="Northern Quill", subject_type="vessel")["abf"]["status"] == "not_applicable"


def test_a_missing_dataset_is_never_a_clean_result(tmp_path):
    r = Screener(tmp_path / "empty").screen(Subject(name="Kellan Dresdorf"))
    assert r["dfat"]["status"] == r["abf"]["status"] == "dataset_unavailable" and r["overall"] == "incomplete"
    assert "sanctions-au refresh" in r["dfat"]["next"]


def test_envelope_reports_versions_staleness_and_the_abf_lag(root):
    s = Screener(root)
    fresh = s.envelope("all", store.now())
    assert set(fresh["dataset_versions"]) == {"dfat", "abf"} and any("monthly" in w for w in fresh["warnings"])
    assert not any("last confirmed" in w for w in fresh["warnings"])
    old = s.envelope("all", store.now() + dt.timedelta(days=10))
    assert any(w.startswith("DFAT data was last confirmed 10 days ago") for w in old["warnings"])
    assert not any(w.startswith("ABF data was last confirmed") for w in old["warnings"])
    assert "dfat" not in s.envelope("abf", store.now())["dataset_versions"]
    assert "legal conclusion" in fresh["disclaimer"]


def test_stale_threshold_is_configurable(root, monkeypatch):
    monkeypatch.setenv("SANCTIONS_DFAT_MAX_AGE_DAYS", "20")
    assert not any("DFAT data was last" in w for w in Screener(root).envelope("all", store.now() + dt.timedelta(days=10))["warnings"])


def test_batch_keeps_order_refs_and_limits(root):
    s = Screener(root)
    out = s.screen_many([Subject(ref="a", name="Kellan Dresdorf"), Subject(ref="b", name="Nobody Atall Known")])
    assert [r["ref"] for r in out["results"]] == ["a", "b"]
    assert out["summary"] == {"subjects": 2, "potential_match": 1, "no_match": 1}
    assert "dataset_versions" in out and "results" in out
    with pytest.raises(ValueError):
        s.screen_many([])
    with pytest.raises(ValueError):
        s.screen_many([Subject(name="Kellan Dresdorf")] * (MAX_BATCH + 1))


def test_same_input_gives_the_same_result_and_no_network_is_used(root, monkeypatch):
    s = Screener(root)
    first = json.dumps(s.screen(Subject(name="Kellan Dresdorf", date_of_birth="1971")), sort_keys=True)

    def refuse(*a, **k):
        raise AssertionError("screening opened a network connection")

    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    assert json.dumps(Screener(root).screen(Subject(name="Kellan Dresdorf", date_of_birth="1971")), sort_keys=True) == first


def test_a_refresh_by_another_process_is_picked_up(root, tmp_path):
    s = Screener(root)
    assert s.screen(Subject(name="Newly Listed Person"))["dfat"]["status"] == "no_match"
    from conftest import DFAT_ROWS, dfat_row, make_xlsx
    from sanctions_au import dfat
    path = make_xlsx(tmp_path / "new.xlsx", [*DFAT_ROWS, dfat_row(9, "Newly Listed Person")])
    store.commit("dfat", path, dfat.parse(path)[0], {}, root=root, at=store.now() + dt.timedelta(seconds=5))
    assert s.screen(Subject(name="Newly Listed Person"))["dfat"]["status"] == "potential_match"


def test_get_record_returns_everything_and_explains_a_bad_id(root):
    s = Screener(root)
    rid = top(s.screen(Subject(name="Kellan Dresdorf")))["record_id"]
    rec = s.record("dfat", rid)
    assert len(rec["record"]["aliases"]) == 2 and rec["dataset_version"].startswith("dfat:")
    with pytest.raises(ValueError, match="only stable within a dataset version"):
        s.record("dfat", "nope")


def test_an_identifier_matches_only_as_a_whole_number(root):
    # The record's additional information holds "Passport no: Freedonia number FX1234567 (expires 2030)".
    for fragment in ("FX12345", "1234567", "X123456", "234567FX"):
        assert screen(root, "dfat", identifier=fragment)["dfat"]["status"] == "no_match", fragment
    for whole in ("FX1234567", "fx-123-4567", "FX 1234567"):
        assert top(screen(root, "dfat", identifier=whole))["confidence"] == "high", whole


def test_imo_and_abn_are_compared_as_digits(root, tmp_path):
    from conftest import ABF_ROWS, DFAT_ROWS, abf_payload, dfat_row, make_xlsx
    from sanctions_au import abf, dfat
    r = tmp_path / "fmt"
    x = make_xlsx(tmp_path / "fmt.xlsx", [*DFAT_ROWS[:-2], dfat_row(3, "NORTHERN QUILL", "Vessel", **{"IMO Number": "IMO 9999991"})])
    store.commit("dfat", x, dfat.parse(x)[0], {}, root=r)
    j = tmp_path / "fmt.json"
    j.write_bytes(abf_payload([{**ABF_ROWS[0], "abn": "11 000 000 000"}]))
    store.commit("abf", j, abf.parse(j.read_bytes()), {}, root=r)
    assert top(screen(r, "dfat", imo="9999991"))["confidence"] == "high"
    assert top(screen(r, "abf", abn="11000000000"), "abf")["confidence"] == "high"
    other = top(screen(r, "abf", name="Quillfeather Staffing", abn="99000000000"), "abf")
    assert any("differs" in c for c in other["conflicts"])


def test_one_invalid_subject_does_not_fail_the_batch(root):
    out = Screener(root).screen_many([Subject(ref="a", name="Kellan Dresdorf"),
                                      Subject(ref="b", name="Quillfeather Staffing", sanctioned_from="last year")])
    assert out["results"][0]["overall"] == "potential_match"
    assert out["results"][1]["overall"] == "invalid_input" and "sanctioned_from" in out["results"][1]["error"]
    assert out["summary"] == {"subjects": 2, "potential_match": 1, "invalid_input": 1}


def test_one_response_names_one_set_of_versions(root, files, monkeypatch):
    from sanctions_au import dfat
    s = Screener(root)
    datasets = s.datasets()
    before = datasets["dfat"].version
    x, _ = files
    store.commit("dfat", x, dfat.parse(x)[0][:-1], {}, root=root, at=store.now() + dt.timedelta(seconds=5), force=True)
    result, env = s.screen(Subject(name="Kellan Dresdorf"), "all", None, datasets), s.envelope("all", store.now(), datasets)
    assert result["dfat"]["dataset_version"] == env["dataset_versions"]["dfat"] == before


@pytest.fixture
def alias_details(root, tmp_path):
    """One listing whose two aliases each have details of their own, as DFAT gives some."""
    rows = [dfat_row(1, "Tobin Ashgrove", **{"Date of Birth": "1963", "Citizenship": "Freedonia",
                                             "Address": "Harbour Street", "Additional Information": "None"}),
            dfat_row("1a", "Rufus Kettering", name_type="Alias", **{
                "Date of Birth": "1965", "Citizenship": "Ruritania", "Address": "9 Juniper Crescent",
                "Additional Information": "Passport ZZ7654321"}),
            dfat_row("1b", "Anton Bellweather", name_type="Alias", **{
                "Date of Birth": "1963", "Citizenship": "Freedonia", "Address": "4 Lantern Parade"})]
    x = make_xlsx(tmp_path / "alias.xlsx", rows)
    store.commit("dfat", x, dfat.parse(x)[0], {}, root=root, force=True)
    return root


@pytest.mark.parametrize("extra", [{"date_of_birth": "1965"}, {"country": "Ruritania"}, {"address": "Juniper Crescent"}])
def test_an_aliass_own_details_agree_and_are_credited_to_it(alias_details, extra):
    (m,) = screen(alias_details, name="Rufus Kettering", **extra)["dfat"]["matches"]
    assert m["confidence"] == "high" and m["conflicts"] == []
    assert m["matched_on"][-1]["method"].endswith("for the alias Rufus Kettering")


def test_an_identifier_given_only_for_an_alias_is_found(alias_details):
    (m,) = screen(alias_details, name="Tobin Ashgrove", identifier="ZZ7654321")["dfat"]["matches"]
    assert m["confidence"] == "high" and "for the alias Rufus Kettering" in m["matched_on"][-1]["method"]


def test_details_no_name_on_the_listing_has_still_conflict(alias_details):
    (m,) = screen(alias_details, name="Rufus Kettering", date_of_birth="1980", country="Testland")["dfat"]["matches"]
    assert m["confidence"] == "low" and len(m["conflicts"]) == 2
    assert "1963; 1965" in m["conflicts"][0]
    # One word from each of two aliases' addresses is not an address match.
    (m,) = screen(alias_details, name="Rufus Kettering", address="Juniper Lantern")["dfat"]["matches"]
    assert m["confidence"] == "medium"


def test_a_hosted_server_limits_the_names_in_one_call_and_says_nothing_was_screened(root):
    hosted, own = Screener(root), Screener(root)
    hosted.hosted = True
    many = [f"Nobody Listed {i}" for i in range(MAX_HOSTED_NAMES)]
    with pytest.raises(ValueError, match="nothing was screened"):
        hosted.screen(Subject(name="Kellan Dresdorf", aliases=many))
    with pytest.raises(ValueError, match="nothing was screened"):  # the whole call, so that no subject is missed quietly
        hosted.screen_many([Subject(name="Kellan Dresdorf", aliases=many[:3])] * 51)
    allowed = [Subject(name="Kellan Dresdorf", aliases=many[:1])] * MAX_BATCH
    assert hosted.screen_many(allowed)["summary"] == own.screen_many(allowed)["summary"] == {"subjects": MAX_BATCH, "potential_match": MAX_BATCH}
    assert own.screen(Subject(name="Kellan Dresdorf", aliases=many))["overall"] == "potential_match"

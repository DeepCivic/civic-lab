"""The snapshot a package ships (data/dfat.json): how it is written, checked and chosen. Synthetic data only."""

import datetime as dt
import importlib.util
import json
import re
from pathlib import Path

import pytest
from conftest import DFAT_ROWS, dfat_row, make_xlsx

from sanctions_au import abf, dfat, store
from sanctions_au.service import Screener, Subject
from sanctions_au.store import DatasetError

PKG = Path(__file__).resolve().parent.parent
T0 = dt.datetime(2026, 11, 1, 9, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)


def _tool():
    spec = importlib.util.spec_from_file_location("build_dfat_bundle", PKG / "tools" / "build_dfat_bundle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def ship(tmp_path, monkeypatch):
    """Install a bundled DFAT snapshot built from `rows`, retrieved at `at`, as the package's own."""
    bundle_dir = tmp_path / "pkgdata"
    bundle_dir.mkdir()
    monkeypatch.setattr(store, "BUNDLED_DIR", bundle_dir)

    def install(rows=DFAT_ROWS, at=T0):
        x = make_xlsx(tmp_path / f"ship-{at:%Y%m%d%H%M}.xlsx", rows)
        (bundle_dir / "dfat.json").write_bytes(_tool().build(x, at).encode("utf-8"))
        return bundle_dir / "dfat.json"
    return install


def _refresh(root, tmp_path, rows=DFAT_ROWS, at=T0, **kw):
    x = make_xlsx(tmp_path / f"local-{at:%Y%m%d%H%M}.xlsx", rows)
    recs, _ = dfat.parse(x)
    return store.commit("dfat", x, recs, {}, root=root, at=at, **kw)


def test_the_bundle_is_what_a_refresh_of_the_same_file_stores(tmp_path, ship):
    path = ship()
    meta = json.loads(path.read_text())["meta"]
    root = tmp_path / "d"
    res = _refresh(root, tmp_path)
    local = json.loads(next((root / "snapshots" / "dfat").iterdir()).joinpath("meta.json").read_text())
    assert meta["dataset_version"] == res.version          # same file, same time: same id
    assert meta["records_sha256"] == local["records_sha256"] and meta["source_sha256"] == local["source_sha256"]
    assert meta["origin"] == "bundled" and meta["source_file"] is None


def test_the_same_workbook_and_time_give_the_same_bytes(tmp_path):
    x = make_xlsx(tmp_path / "f.xlsx", DFAT_ROWS)
    tool = _tool()
    assert tool.build(x, T0) == tool.build(x, T0)
    assert tool.build(x, T0) != tool.build(x, T0 + DAY)


def test_with_no_refresh_the_bundle_is_screened_against(tmp_path, ship):
    ship()
    s = Screener(tmp_path / "empty")
    r = s.screen(Subject(name="Kellan Dresdorf", date_of_birth="1971"), "dfat")
    assert r["dfat"]["status"] == "potential_match"
    assert s.status(T0)["datasets"]["dfat"]["origin"] == "bundled"
    assert s.status(T0)["datasets"]["abf"]["available"] is False   # only DFAT is bundled


def test_without_a_bundle_or_a_refresh_nothing_is_screened(tmp_path):
    r = Screener(tmp_path / "empty").screen(Subject(name="Kellan Dresdorf"), "dfat")
    assert r["dfat"]["status"] == "dataset_unavailable"


def test_the_more_recently_confirmed_copy_wins(tmp_path, ship):
    root = tmp_path / "d"
    ship(at=T0 + DAY)
    _refresh(root, tmp_path, [*DFAT_ROWS, dfat_row(9, "Newly Listed")], at=T0)
    assert store.current("dfat", root)[2] == "bundled"          # package newer than the last refresh
    _refresh(root, tmp_path, [*DFAT_ROWS, dfat_row(9, "Newly Listed")], at=T0 + 2 * DAY)
    assert store.current("dfat", root)[2] == "data_dir"         # reconfirmed later: the refresh wins
    ds = store.load("dfat", root)
    assert ds.origin == "data_dir" and len(ds.records) == 5


def test_on_a_tie_the_data_directory_wins(tmp_path, ship):
    root = tmp_path / "d"
    ship(at=T0)
    _refresh(root, tmp_path, at=T0)
    assert store.current("dfat", root)[2] == "data_dir"


def test_a_running_screener_switches_when_a_refresh_overtakes_the_bundle(tmp_path, ship):
    root = tmp_path / "d"
    ship(at=T0)
    s = Screener(root)
    assert s.dataset("dfat").origin == "bundled"
    _refresh(root, tmp_path, [*DFAT_ROWS, dfat_row(9, "Newly Listed")], at=T0 + DAY)
    assert s.dataset("dfat").origin == "data_dir" and len(s.dataset("dfat").records) == 5


def test_a_damaged_bundle_is_never_screened_against(tmp_path, ship):
    path = ship()
    path.write_text(path.read_text().replace("Marisol Venn", "Marisol Vent"))
    with pytest.raises(DatasetError, match="integrity"):
        store.load("dfat", tmp_path / "empty")
    with pytest.raises(DatasetError, match="integrity"):   # as for a damaged refreshed snapshot: reported
        Screener(tmp_path / "empty2").screen(Subject(name="Marisol Vent"), "dfat")


def test_a_damaged_bundle_does_not_block_a_refreshed_copy_or_a_refresh(tmp_path, ship):
    path = ship(at=T0 + 5 * DAY)
    path.write_text(path.read_text().replace("Marisol Venn", "Marisol Vent"))
    root = tmp_path / "d"
    assert _refresh(root, tmp_path, at=T0).outcome == "new"     # the refresh it recommends still works
    ds = store.load("dfat", root)
    assert ds.origin == "data_dir"


def test_a_bundle_of_another_schema_is_refused(tmp_path, ship):
    path = ship()
    doc = json.loads(path.read_text())
    doc["schema"] = "sanctions-au/dfat@2"
    path.write_text(json.dumps(doc))
    with pytest.raises(DatasetError, match="schema"):
        store.load("dfat", tmp_path / "empty")


def test_the_drop_guard_compares_with_the_bundle_in_use(tmp_path, ship):
    many = [*DFAT_ROWS, *(dfat_row(100 + i, f"Listed Person {i}") for i in range(20))]
    ship(many, at=T0)
    root = tmp_path / "d"
    with pytest.raises(DatasetError, match="broken download"):
        _refresh(root, tmp_path, DFAT_ROWS, at=T0 + DAY)
    assert store.current("dfat", root)[2] == "bundled"
    assert _refresh(root, tmp_path, DFAT_ROWS, at=T0 + DAY, force=True).outcome == "new"


def test_the_tool_refuses_a_time_without_a_zone_and_a_bad_workbook(tmp_path, capsys):
    tool = _tool()
    x = make_xlsx(tmp_path / "f.xlsx", DFAT_ROWS)
    with pytest.raises(SystemExit):
        tool.main([str(x), "--retrieved-at", "2026-12-15T22:28:53", "--out", str(tmp_path / "o.json")])
    bad = tmp_path / "bad.xlsx"
    bad.write_bytes(b"<html>blocked</html>")
    assert tool.main([str(bad), "--retrieved-at", "2026-12-15T22:28:53Z", "--out", str(tmp_path / "o.json")]) == 1
    assert "not built" in capsys.readouterr().err and not (tmp_path / "o.json").exists()
    assert tool.main([str(x), "--retrieved-at", "2026-12-15T22:28:53Z", "--out", str(tmp_path / "o.json")]) == 0
    assert json.loads((tmp_path / "o.json").read_text())["meta"]["retrieved_at"] == "2026-12-15T22:28:53+00:00"


def _refused_by_dfat(user_agent: str) -> bool:
    """What DFAT's site refused when probed on 16 December 2026: any URL (403), and the word github (reset)."""
    return bool(re.search(r"https?://|github", user_agent, re.I))


def test_the_client_names_itself_without_a_url():
    assert not _refused_by_dfat(abf.USER_AGENT) and abf.USER_AGENT.startswith("sanctions-au/")
    assert _refused_by_dfat("sanctions-au (+https://github.com/DeepCivic/civic-lab)")   # the one that was refused

"""The DFAT snapshot this package ships (src/sanctions_au/data/dfat.json), checked as it is: real list data, read
only here. The same checks run on every regenerated copy before it is proposed."""

import datetime as dt
import json
import re

import pytest
from conftest import SHIPPED_BUNDLE_DIR

from sanctions_au import dfat, store
from sanctions_au.service import Screener, Subject
from sanctions_au.store import DatasetError

SHIPPED = SHIPPED_BUNDLE_DIR / "dfat.json"


@pytest.fixture
def shipped(monkeypatch):
    monkeypatch.setattr(store, "BUNDLED_DIR", SHIPPED_BUNDLE_DIR)
    return json.loads(SHIPPED.read_text(encoding="utf-8"))


def test_it_passes_its_own_integrity_check(shipped):
    meta, records = store.bundled("dfat")
    assert meta["source"] == "dfat" and meta["origin"] == "bundled"
    assert shipped["schema"] == store.BUNDLE_SCHEMA and meta["record_count"] == len(records)
    assert meta["parser_version"] == store.PARSER_VERSION
    at = dt.datetime.fromisoformat(meta["retrieved_at"])
    assert meta["dataset_version"] == f"dfat:{store.snapshot_id(at, meta['source_sha256'])}"


def test_it_says_where_it_came_from_and_under_what_licence(shipped):
    (src,) = shipped["sources"]
    assert src["licence"] == "CC BY 4.0" and src["attribution"].startswith("Department of Foreign Affairs and Trade")
    assert src["url"] == dfat.SOURCE_URL == shipped["meta"]["source_url"]
    assert re.fullmatch(r"[0-9a-f]{64}", src["sha256"]) and src["sha256"] == shipped["meta"]["source_sha256"]
    assert src["retrieved"] == shipped["meta"]["retrieved_at"]


def test_every_record_has_the_shape_the_screener_reads(shipped):
    records = shipped["records"]
    assert len(records) > 1000   # the list held 4,024 listings in December 2026; far fewer is a broken build
    ids = [r["id"] for r in records]
    assert len(ids) == len(set(ids))
    for r in records:
        assert r["type"] in dfat.TYPES and r["name"].strip()
        assert all(a["kind"] in {"alias", "original_script"} and a["name"].strip() for a in r["aliases"])


def test_a_listed_name_is_found_and_a_changed_copy_is_refused(shipped, tmp_path, monkeypatch):
    first = shipped["records"][0]
    s = Screener(tmp_path / "empty")
    r = s.screen(Subject(name=first["name"]), "dfat")
    assert r["dfat"]["status"] == "potential_match" and r["dfat"]["dataset_version"] == shipped["meta"]["dataset_version"]
    assert any(m["record"]["id"] == first["id"] for m in r["dfat"]["matches"])
    assert s.status()["datasets"]["dfat"]["origin"] == "bundled"

    damaged_dir = tmp_path / "damaged"
    damaged_dir.mkdir()
    text = SHIPPED.read_text(encoding="utf-8")
    (damaged_dir / "dfat.json").write_text(text.replace(json.dumps(first["name"], ensure_ascii=False),
                                                                        json.dumps(first["name"] + "x", ensure_ascii=False), 1),
                                           encoding="utf-8")
    monkeypatch.setattr(store, "BUNDLED_DIR", damaged_dir)
    with pytest.raises(DatasetError, match="integrity"):
        store.load("dfat", tmp_path / "empty")

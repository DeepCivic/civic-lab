"""The phrase data: the generator turns Harper's mod.rs into data/phrases.json the same way every time and records
the commit it read; the grammar checker reads exactly that file."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import generate_phrase_data as G  # noqa: E402

MOD_RS = """
    add_1_to_1_mappings!(group, {
        "Bridge" => ("a bridge to far", "a bridge too far"),
        "Worst"  => ("a lot  worst", "a lot worse"),
        "Same"   => ("as is", "as is"),
    });
    add_many_to_many_mappings!(group, {
        "Tangent" => (&["a side tangent"], &["a tangent", "an aside"]),
        "Grail" => (
            &[
                (
                    &["holy grale",
                      "holly grail"],
                    &["holy grail"]
                ),
                // (&["left out"], &["on purpose"]),
                (&["to fine a point"], &["too fine a point"], ),
            ],
    });
"""
COMMIT = "0" * 39 + "1"


def test_generator_extracts_orders_and_records_its_source(tmp_path):
    src = tmp_path / "mod.rs"
    src.write_text(MOD_RS)
    out = tmp_path / "phrases.json"
    G.main([str(src), "--commit", COMMIT, "--out", str(out)])
    doc = json.loads(out.read_text())
    assert doc["schema"] == "writing-au/phrases@1" and doc["source"]["commit"] == COMMIT
    # single-spaced, lower-case keys, sorted; a phrase that only corrects to itself is dropped
    assert doc["phrases"] == {"a bridge to far": ["a bridge too far"], "a lot worst": ["a lot worse"],
                              "a side tangent": ["a tangent", "an aside"], "holly grail": ["holy grail"],
                              "holy grale": ["holy grail"], "to fine a point": ["too fine a point"]}
    first = out.read_bytes()
    G.main([str(src), "--commit", COMMIT, "--out", str(out)])
    assert out.read_bytes() == first


def test_generator_refuses_a_commit_that_is_not_a_full_id(tmp_path):
    src = tmp_path / "mod.rs"
    src.write_text(MOD_RS)
    with pytest.raises(SystemExit):
        G.main([str(src), "--commit", "main", "--out", str(tmp_path / "p.json")])


def test_the_checker_reads_the_shipped_file():
    from writing_au import grammar
    doc = json.loads((ROOT / "src/writing_au/data/phrases.json").read_text(encoding="utf-8"))
    assert doc["schema"] == G.SCHEMA and grammar.PHRASE_CORRECTIONS == doc["phrases"]
    assert len(doc["phrases"]) > 400

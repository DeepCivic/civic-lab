"""Regenerate ``data/phrases.json`` from Harper's phrase_set_corrections source.

Usage:
    python tools/generate_phrase_data.py MOD_RS [--commit SHA] [--out PATH]

MOD_RS is harper-core/src/linting/phrase_set_corrections/mod.rs from a Harper checkout; --commit is the Harper
commit it was read at, recorded in the file so the data names its exact source (NOTICE). Extracts both the 1-to-1
and many-to-many phrase mappings and writes them, sorted, to src/writing_au/data/phrases.json (or --out). The same
source gives the same file byte for byte. Harper is Apache-2.0 licensed; see NOTICE.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "src" / "writing_au" / "data" / "phrases.json"
SCHEMA = "writing-au/phrases@1"
SOURCE_PATH = "harper-core/src/linting/phrase_set_corrections/mod.rs"


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def extract(src: str) -> dict[str, list[str]]:
    src = re.sub(r"^\s*//.*$", "", src, flags=re.M)  # a comment may quote phrases left out on purpose
    one_start = src.index("add_1_to_1_mappings!(group")
    many_start = src.index("add_many_to_many_mappings!(group")
    phrases: dict[str, list[str]] = {}

    for bad, good in re.findall(r'\(\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,?\s*\)', src[one_start:many_start]):
        phrases.setdefault(_norm(bad), [])
        if good not in phrases[_norm(bad)]:
            phrases[_norm(bad)].append(good)

    for badg, goodg in re.findall(r'\(\s*&\[([^\]]*)\]\s*,\s*&\[([^\]]*)\]\s*,?\s*\)', src[many_start:], re.S):
        bads = re.findall(r'"([^"]+)"', badg)
        goods = re.findall(r'"([^"]+)"', goodg)
        for b in bads:
            phrases.setdefault(_norm(b), [])
            for g in goods:
                if g not in phrases[_norm(b)]:
                    phrases[_norm(b)].append(g)

    return {k: v for k, v in phrases.items() if k and v and any(_norm(x) != k for x in v)}


def document(phrases: dict[str, list[str]], commit: str | None) -> dict:
    return {
        "schema": SCHEMA,
        "about": "Phrase-correction data for the grammar checker, extracted from Harper's phrase_set_corrections rule "
                 "set (Apache-2.0). Each entry maps a non-standard phrase (lower-case, single-spaced) to one or more "
                 "suggested corrections. Do not edit by hand; regenerate with tools/generate_phrase_data.py. See NOTICE.",
        "source": {"repo": "https://github.com/Automattic/harper", "path": SOURCE_PATH, "commit": commit,
                   "licence": "Apache-2.0"},
        "phrases": dict(sorted(phrases.items())),
    }


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mod_rs", type=Path)
    ap.add_argument("--commit", help="the Harper commit MOD_RS was read at")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    if a.commit is not None and not re.fullmatch(r"[0-9a-f]{40}", a.commit):
        ap.error("--commit must be a full 40-character commit id")
    doc = document(extract(a.mod_rs.read_text(encoding="utf-8")), a.commit)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {len(doc['phrases'])} phrases to {a.out}")


if __name__ == "__main__":
    main()

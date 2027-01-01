"""Write src/sanctions_au/data/dfat.json, the DFAT snapshot the package ships, from the published workbook.

    python tools/build_dfat_bundle.py Australian_Sanctions_Consolidated_List.xlsx \
        --retrieved-at 2026-12-15T22:28:53Z [--out src/sanctions_au/data/dfat.json]

The workbook is parsed by the server's own parser (sanctions_au.dfat), so the bundle holds exactly the records
`sanctions-au refresh --dfat-file` would store, with the same records hash. `--retrieved-at` is when the file was
downloaded from DFAT; it is given, never read from the clock, so the same file and time give the same bytes.

Never edit dfat.json by hand: regenerate it from the workbook.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))  # runs from a checkout without installing the package

from sanctions_au import dfat, store  # noqa: E402

LICENCE = "CC BY 4.0"
SOURCE = {
    "id": "dfat-consolidated-list",
    "title": "Australian Sanctions Consolidated List",
    "publisher": "Department of Foreign Affairs and Trade",
    "url": dfat.SOURCE_URL,
    "page": dfat.PAGE_URL,
    "licence": LICENCE,
    "licence_url": "https://creativecommons.org/licenses/by/4.0/",
    "terms_url": "https://www.dfat.gov.au/about-us/about-this-website/copyright",
    "attribution": "Department of Foreign Affairs and Trade website – www.dfat.gov.au",
    "changes": "Parsed from the published workbook into one record per listing, its aliases and original-script "
               "names grouped under it. An alias keeps any details the workbook gives that differ from the "
               "main name's. No listing is added, removed or edited.",
}


def utc(value: str) -> dt.datetime:
    at = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if at.tzinfo is None:
        raise argparse.ArgumentTypeError(f"{value!r} has no time zone; give UTC, e.g. 2026-12-15T22:28:53Z")
    return at.astimezone(dt.timezone.utc).replace(microsecond=0)


def build(xlsx: Path, retrieved_at: dt.datetime) -> str:
    records, facts = dfat.parse(xlsx)
    raw_sha = hashlib.sha256(xlsx.read_bytes()).hexdigest()
    source = {**SOURCE, "retrieved": retrieved_at.isoformat(), "sha256": raw_sha}
    meta = {"source_url": dfat.SOURCE_URL, "list_date": facts["list_date"], "sheet_name": facts["sheet_name"],
            "name_rows": facts["name_rows"]}
    return store.bundle_document("dfat", raw_sha, records, meta, retrieved_at, [source])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("xlsx", type=Path, help="the workbook as downloaded from DFAT")
    ap.add_argument("--retrieved-at", type=utc, required=True, help="when it was downloaded (ISO 8601, with zone)")
    ap.add_argument("--out", type=Path, default=HERE.parent / "src" / "sanctions_au" / "data" / "dfat.json")
    args = ap.parse_args(argv)
    try:
        text = build(args.xlsx, args.retrieved_at)
    except (ValueError, OSError) as exc:  # DatasetError is a ValueError: a changed layout stops here
        print(f"not built: {exc}", file=sys.stderr)
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(text.encode("utf-8"))  # bytes: the same file on every platform
    print(f"{args.out}: {text.count(chr(10))} lines, {len(text.encode('utf-8'))} bytes", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

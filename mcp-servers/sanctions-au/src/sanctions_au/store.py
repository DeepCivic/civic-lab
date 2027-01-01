"""Versioned, immutable snapshots of the two source datasets, and the pointer to the current one.

Layout under the data directory:

    snapshots/<source>/<UTC time>-<sha256[:10]>-p<parser version>/
        source.<ext>     the file exactly as received
        records.jsonl    the parsed records, one per line
        meta.json        what it came from, when, and the hashes of both files
    current/<source>.json    which snapshot is current, and when it was last confirmed

A snapshot directory is written whole under a temporary name, then renamed into place, and its
files are made read-only. Nothing in it is edited afterwards. The pointer is the only file that
changes, and it is replaced atomically, only after the new snapshot has been parsed and checked.
A failed refresh therefore leaves the previous dataset exactly as it was.

The package can also ship a snapshot of its own: data/<source>.json, written by
tools/build_dfat_bundle.py from the published file (never edited by hand). It holds the same
records and the same hashes a refresh of that file would store, so it is checked the same way.
Screening uses whichever of the two was confirmed against the publisher more recently: a refresh
newer than the package wins, and a package newer than the last refresh wins. The one in use is
named in `dataset_status` (origin: data_dir or bundled).
"""

from __future__ import annotations

import datetime as dt
import functools
import hashlib
import json
import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Raised when the same file would give different records, and part of the snapshot id, so one dataset_version never names
# two sets of records. 2: aliases keep the details DFAT gives only for them.
PARSER_VERSION = 2
# A new snapshot with far fewer records than the current one is more likely a broken download
# than a real change, so it is refused unless the person refreshing says otherwise.
MIN_RETAINED_FRACTION = 0.5
SOURCES = ("dfat", "abf")
BUNDLE_SCHEMA = "sanctions-au/dfat@1"
BUNDLED_DIR = Path(__file__).with_name("data")


class DatasetError(ValueError):
    """A dataset is missing, unreadable, or failed a check. The message says what to do."""


def data_dir() -> Path:
    env = os.getenv("SANCTIONS_DATA_DIR")
    if env:
        return Path(env).expanduser()
    if os.name == "nt":
        return Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "sanctions-au"
    return Path(os.getenv("XDG_DATA_HOME", str(Path.home() / ".local" / "share"))) / "sanctions-au"


def now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def records_jsonl(records: list[dict[str, Any]]) -> bytes:
    """The one serialisation records are hashed in. Bytes, not text, so that a snapshot written on Windows
    (no newline translation) hashes the same as the bundled one."""
    return "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in records).encode("utf-8")


def snapshot_id(at: dt.datetime, source_sha256: str) -> str:
    return f"{at.strftime('%Y%m%dT%H%M%SZ')}-{source_sha256[:10]}-p{PARSER_VERSION}"


@dataclass(frozen=True)
class Dataset:
    source: str
    version: str  # "<source>:<snapshot id>", the value quoted in every screening result
    meta: dict[str, Any]
    checked_at: dt.datetime  # when this snapshot was last confirmed to match the published source
    records: list[dict[str, Any]]
    origin: str = "data_dir"  # or "bundled": the snapshot shipped in the package


@dataclass(frozen=True)
class CommitResult:
    outcome: str  # "new" | "unchanged"
    version: str
    record_count: int
    previous_record_count: int | None


def pointer(root: Path, source: str) -> dict[str, Any] | None:
    p = root / "current" / f"{source}.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise DatasetError(f"{p} is unreadable ({exc}); refresh the {source} dataset") from exc


@functools.lru_cache(maxsize=4)
def _read_bundle(path: Path, mtime_ns: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    source = path.stem
    fix = f"reinstall sanctions-au, or run `sanctions-au refresh --source {source}`"
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        if doc.get("schema") != BUNDLE_SCHEMA:
            raise DatasetError(f"the {source} snapshot bundled with this package has schema {doc.get('schema')!r}, "
                               f"not {BUNDLE_SCHEMA!r}; {fix}")
        meta, records = doc["meta"], doc["records"]
        if (hashlib.sha256(records_jsonl(records)).hexdigest() != meta["records_sha256"]
                or len(records) != meta["record_count"] or meta["source"] != source):
            raise DatasetError(f"the {source} snapshot bundled with this package fails its integrity check; {fix}")
        dt.datetime.fromisoformat(meta["retrieved_at"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        if isinstance(exc, DatasetError):
            raise
        raise DatasetError(f"the {source} snapshot bundled with this package is unreadable ({exc!r}); {fix}") from exc
    return meta, records


def bundled(source: str) -> tuple[dict[str, Any], list[dict[str, Any]]] | None:
    """The snapshot shipped in the package, checked against its own hashes, or None if it ships none.
    Read once per process (the package does not change under a running server)."""
    path = BUNDLED_DIR / f"{source}.json"
    if not path.is_file():
        return None
    return _read_bundle(path, path.stat().st_mtime_ns)


def current(source: str, root: Path | None = None) -> tuple[str, dt.datetime, str] | None:
    """(dataset_version, last confirmed, origin) of the dataset screening uses, or None if there is none:
    the data directory's or the bundled one, whichever was confirmed against the publisher more recently.
    On a tie the data directory's wins, as the one the operator chose. A damaged bundle is reported only
    when there is nothing else to screen against."""
    root = root or data_dir()
    ptr = pointer(root, source)
    local = None
    if ptr is not None:
        try:
            local = (f"{source}:{ptr['snapshot_id']}", dt.datetime.fromisoformat(ptr["checked_at"]), "data_dir")
        except (KeyError, ValueError, TypeError) as exc:
            raise DatasetError(f"{root / 'current' / (source + '.json')} is unreadable ({exc!r}); "
                               f"refresh the {source} dataset") from exc
    try:
        b = bundled(source)
    except DatasetError:
        if local is None:
            raise
        return local  # a damaged bundle is never screened against, and must not block a good refreshed copy
    shipped = (b[0]["dataset_version"], dt.datetime.fromisoformat(b[0]["retrieved_at"]), "bundled") if b else None
    if local and (shipped is None or local[1] >= shipped[1]):
        return local
    return shipped


def load(source: str, root: Path | None = None) -> Dataset | None:
    """The dataset screening uses for a source (see current()), or None if there is none. The records are
    checked against the hash recorded when they were written, so a damaged snapshot is reported
    instead of being screened against."""
    root = root or data_dir()
    cur = current(source, root)
    if cur is None:
        return None
    if cur[2] == "bundled":
        meta, records = bundled(source)
        return Dataset(source, cur[0], meta, cur[1], records, origin="bundled")
    ptr = pointer(root, source)
    snap = root / "snapshots" / source / ptr["snapshot_id"]
    try:
        meta = json.loads((snap / "meta.json").read_text(encoding="utf-8"))
        records_path = snap / "records.jsonl"
        if _sha256(records_path) != meta["records_sha256"]:
            raise DatasetError(f"{source} snapshot {ptr['snapshot_id']} fails its integrity check; "
                               f"run `sanctions-au refresh --source {source}`")
        records = [json.loads(line) for line in records_path.read_text(encoding="utf-8").splitlines()]
        checked = dt.datetime.fromisoformat(ptr["checked_at"])
    except (OSError, ValueError, KeyError) as exc:
        if isinstance(exc, DatasetError):
            raise
        raise DatasetError(f"{source} snapshot {ptr['snapshot_id']} is unreadable ({exc!r}); "
                           f"run `sanctions-au refresh --source {source}`") from exc
    return Dataset(source, f"{source}:{ptr['snapshot_id']}", meta, checked, records)


def commit(source: str, raw_file: Path, records: list[dict[str, Any]], extra_meta: dict[str, Any],
           *, root: Path | None = None, force: bool = False, at: dt.datetime | None = None) -> CommitResult:
    """Store a parsed snapshot and make it current. Raises DatasetError, changing nothing, if it
    looks wrong. Identical content to the current snapshot only refreshes the confirmation time."""
    root, at = root or data_dir(), at or now()
    if not records:
        raise DatasetError(f"the new {source} data holds no records; the existing dataset was kept")
    digest = _sha256(raw_file)
    ptr = pointer(root, source)
    previous: dict[str, Any] | None = None
    intact = False
    if ptr:
        snap = root / "snapshots" / source / ptr["snapshot_id"]
        try:
            previous = json.loads((snap / "meta.json").read_text("utf-8"))
            intact = _sha256(snap / "records.jsonl") == previous["records_sha256"]
        except (OSError, ValueError, KeyError, TypeError):
            previous = None  # a damaged current snapshot must not block its own replacement
    prev_count = previous.get("record_count") if previous else None

    # Identical source, an intact snapshot and the same parser: only the confirmation time changes. A damaged
    # snapshot is never confirmed, nor one an older parser read: the same source is written again as a new snapshot.
    if (previous and intact and previous.get("source_sha256") == digest
            and previous.get("parser_version") == PARSER_VERSION):
        _write_atomic(root / "current" / f"{source}.json",
                      json.dumps({"snapshot_id": ptr["snapshot_id"], "checked_at": at.isoformat()}))
        return CommitResult("unchanged", f"{source}:{ptr['snapshot_id']}", len(records), prev_count)

    try:
        in_use = current(source, root)
    except DatasetError:  # a damaged bundle (or pointer) must not block the refresh that replaces it
        in_use = None
    if in_use and in_use[2] == "bundled":  # the drop guard compares with what screening uses now
        prev_count = bundled(source)[0]["record_count"]

    if prev_count and not force and len(records) < prev_count * MIN_RETAINED_FRACTION:
        raise DatasetError(f"the new {source} data has {len(records)} records against {prev_count} in the current "
                           "dataset. That is more likely a broken download than a real change, so the current "
                           "dataset was kept. Re-run with --force if the drop is real.")

    snap_id = snapshot_id(at, digest)
    n = 1
    while (root / "snapshots" / source / snap_id).exists():  # e.g. repairing a snapshot written this second
        n += 1
        snap_id = f"{snapshot_id(at, digest)}-{n}"
    final = root / "snapshots" / source / snap_id
    final.parent.mkdir(parents=True, exist_ok=True)
    building = Path(tempfile.mkdtemp(dir=final.parent, prefix=".building-"))
    try:
        shutil.copyfile(raw_file, building / f"source{raw_file.suffix}")
        (building / "records.jsonl").write_bytes(records_jsonl(records))
        meta = {"source": source, "snapshot_id": snap_id, "dataset_version": f"{source}:{snap_id}",
                "source_file": f"source{raw_file.suffix}", "source_sha256": digest,
                "records_sha256": _sha256(building / "records.jsonl"), "record_count": len(records),
                "retrieved_at": at.isoformat(), "parser_version": PARSER_VERSION, **extra_meta}
        (building / "meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True), encoding="utf-8")
        for f in building.iterdir():
            f.chmod(0o444)
        building.rename(final)
    except BaseException:
        for f in building.glob("*"):
            f.chmod(0o644)
        shutil.rmtree(building, ignore_errors=True)
        raise
    _write_atomic(root / "current" / f"{source}.json",
                  json.dumps({"snapshot_id": snap_id, "checked_at": at.isoformat()}))
    return CommitResult("new", f"{source}:{snap_id}", len(records), prev_count)


def bundle_document(source: str, raw_sha256: str, records: list[dict[str, Any]], extra_meta: dict[str, Any],
                    retrieved_at: dt.datetime, sources: list[dict[str, Any]]) -> str:
    """The text of data/<source>.json: the meta a refresh of the same file at `retrieved_at` would write (same
    snapshot id, same records hash), the records, and where they came from. No clock: the same inputs give the
    same bytes. One record per line, so a change between two versions reads as a short diff."""
    at = retrieved_at.astimezone(dt.timezone.utc).replace(microsecond=0)
    if not records:
        raise DatasetError(f"the {source} data holds no records; nothing to bundle")
    sid = snapshot_id(at, raw_sha256)
    meta = {"source": source, "snapshot_id": sid, "dataset_version": f"{source}:{sid}",
            "source_file": None,  # the workbook itself is not shipped; source_sha256 identifies it
            "source_sha256": raw_sha256, "records_sha256": hashlib.sha256(records_jsonl(records)).hexdigest(),
            "record_count": len(records), "retrieved_at": at.isoformat(), "parser_version": PARSER_VERSION,
            **extra_meta, "origin": "bundled"}
    head = json.dumps({"schema": BUNDLE_SCHEMA, "sources": sources, "meta": meta},
                      indent=1, ensure_ascii=False, sort_keys=True)
    body = ",\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in records)
    return head[:-2] + ',\n "records": [\n' + body + "\n ]\n}\n"

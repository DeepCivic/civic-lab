"""The bundled knowledge base (schema procurement-grants-au/kb@2): load it, fill in what the file leaves out, and
look things up. Read-only and offline.

The file keeps a heading path and a set of label rules once and gives each passage an index, and leaves out fields
at their usual value (`about.defaults`). Everything returned from here is expanded back, so a caller never sees
the compact form.
"""

from __future__ import annotations

import functools
import json
import os
from collections import defaultdict
from pathlib import Path

from . import search

SCHEMA = "procurement-grants-au/kb@2"
ENV = "PROCUREMENT_GRANTS_AU_KB"
BUNDLED = Path(__file__).resolve().parent / "data" / "kb.json"


def kb_path() -> Path:
    p = os.environ.get(ENV)
    return Path(p).expanduser() if p else BUNDLED


class KB:
    def __init__(self, data: dict):
        schema = data.get("schema")
        if schema != SCHEMA:
            raise ValueError(f"this server reads {SCHEMA}; the knowledge base at hand is {schema!r}. Install a release "
                             f"that bundles {SCHEMA}, or set {ENV} to one.")
        self.data = data
        self.as_at: str = data["as_at"]
        self.about: dict = data["about"]
        self.defaults: dict = data["about"]["defaults"]
        self.paths: list[list[str]] = data["paths"]
        self.rule_sets: list[dict] = data["label_rule_sets"]
        self.sources = {s["id"]: s for s in data["sources"]}
        self.attribution_by_source = {a["source"]: a for a in data["attribution"]}
        self.passages: list[dict] = data["passages"]
        self.by_id = {p["id"]: i for i, p in enumerate(self.passages)}
        self.by_source: dict[str, list[int]] = defaultdict(list)
        for i, p in enumerate(self.passages):
            self.by_source[p["source"]].append(i)
        self.qa = {q["id"]: q for q in data["qa"]}
        self.topics: dict = data["topics"]
        self.issues: dict = data["parameters"]["issues"]
        self.parameters: dict = data["parameters"]["parameters"]
        self.entities: dict = data["entities"]
        self.glossary: list[dict] = data["glossary"]
        self.binding: dict = data["binding"]
        self.thresholds: dict = data["thresholds"]
        self.index = search.Index([search.passage_fields(p, self.paths) for p in self.passages])
        self.qa_ids = list(self.qa)
        self.qa_index = search.Index([q["question"] for q in self.qa.values()])

    # -- passages ----------------------------------------------------------------------------------------------------

    def get(self, pid: str) -> dict:
        if pid not in self.by_id:
            raise KeyError(f"no passage {pid!r} in this knowledge base")
        return self.passages[self.by_id[pid]]

    def expand(self, p: dict) -> dict:
        """A passage with every field present: defaults filled, its heading path and its label rules spelt out."""
        out = {**self.defaults, **p}
        out["path"] = self.paths[p["path"]] if "path" in p else []
        out["label_rules"] = self.rule_sets[p["label_rules"]] if "label_rules" in p else {}
        out.setdefault("labels", {})
        return out

    def brief(self, p: dict, limit: int = 240) -> dict:
        """What a list of results shows: enough to choose, not the whole text."""
        e = self.expand(p)
        text = " ".join(e["text"].split())
        return {"id": e["id"], "cite": e["cite"], "source": e["source"],
                "excerpt": text if len(text) <= limit else text[: limit - 1].rstrip() + "…",
                "binding": e["binding"], "function": e["labels"].get("function")}

    def neighbours(self, pid: str) -> dict:
        """The passages before and after this one in its source, in text order."""
        i = self.by_id[pid]
        seq = self.by_source[self.passages[i]["source"]]
        k = seq.index(i)
        return {"before": self.passages[seq[k - 1]]["id"] if k > 0 else None,
                "after": self.passages[seq[k + 1]]["id"] if k + 1 < len(seq) else None}

    def matches(self, p: dict, filters: dict) -> bool:
        e = self.expand(p)
        for k, want in filters.items():
            if want is None:
                continue
            if k == "source":
                if e["source"] != want:
                    return False
            elif k == "binding_only":
                if want and not e["binding"]:
                    return False
            else:
                got = e["labels"].get(k)
                vals = got if isinstance(got, list) else ([got] if got else [])
                if want not in vals:
                    return False
        return True

    # -- other lookups -------------------------------------------------------------------------------------------------

    def source(self, sid: str) -> dict:
        if sid not in self.sources:
            raise KeyError(f"no source {sid!r}; dataset_status lists them")
        return self.sources[sid]

    def cite_source(self, sid: str) -> dict:
        s = self.sources[sid]
        return {"id": sid, "title": s["title"], "short": s["short"], "licence": s["licence"]}


@functools.lru_cache(maxsize=1)
def _load_cached(path: str, mtime: float) -> KB:
    return KB(json.loads(Path(path).read_text(encoding="utf-8")))


def load() -> KB:
    p = kb_path()
    if not p.is_file():
        raise ValueError(f"no knowledge base at {p} (set {ENV} to a kb.json)")
    return _load_cached(str(p), p.stat().st_mtime)

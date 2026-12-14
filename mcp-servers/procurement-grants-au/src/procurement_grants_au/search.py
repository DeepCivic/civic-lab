"""Lexical ranking for find_passages and ask: BM25 over words, built when the knowledge base loads. Deterministic: the
same query over the same file gives the same order, ties broken by position in the file. No model and no network."""

from __future__ import annotations

import math
import re
from collections import Counter

WORD = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")
# Words too common in this corpus to tell passages apart. Modal verbs are kept: "must" separates a rule from a
# description.
STOP = frozenset("""a an and are as at be been by for from has have if in into is it its of on or that the their
there these this those to was were which will with""".split())
K1, B = 1.2, 0.75


def stem(w: str) -> str:
    """A light plural fold, so "contracts" finds "contract": enough for ranking, never shown to anyone."""
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w


def tokens(text: str) -> list[str]:
    t = text.lower().replace("’", "'").replace("‑", "-")
    return [stem(w) for w in WORD.findall(t) if w not in STOP]


def passage_fields(p: dict, paths: list[list[str]]) -> str:
    """What a passage is found by: its text, its cite and its heading path."""
    path = " ".join(paths[p["path"]]) if "path" in p else ""
    return f"{p['text']} {p['cite']} {path}"


class Index:
    def __init__(self, texts: list[str]):
        self.docs = [Counter(tokens(t)) for t in texts]
        self.lens = [sum(d.values()) for d in self.docs]
        self.avg = (sum(self.lens) / len(self.lens)) if self.lens else 0.0
        df: Counter = Counter()
        for d in self.docs:
            df.update(d.keys())
        n = len(self.docs)
        self.idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}

    def search(self, query: str, allowed=None) -> list[tuple[float, int]]:
        q = [w for w in dict.fromkeys(tokens(query)) if w in self.idf]
        if not q:
            return []
        out = []
        for i, d in enumerate(self.docs):
            if allowed is not None and i not in allowed:
                continue
            s = 0.0
            for w in q:
                f = d.get(w)
                if f:
                    s += self.idf[w] * f * (K1 + 1) / (f + K1 * (1 - B + B * self.lens[i] / (self.avg or 1)))
            if s > 0:
                out.append((round(s, 6), i))
        out.sort(key=lambda x: (-x[0], x[1]))
        return out

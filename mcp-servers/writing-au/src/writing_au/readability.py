"""Reading age / grade level mapped to the Australian school system.

textstat produces a US-grade Flesch-Kincaid score. Australian school years
align almost 1:1 with US grades (both start formal schooling at ~age 5), so we
map the grade directly to an Australian year level and an approximate reading
age (age in years is roughly grade + 5).
"""

from __future__ import annotations

import threading
import zipfile
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from importlib import resources

import textstat

# textstat (0.7.10 and later) counts syllables with NLTK's CMU Pronouncing Dictionary. The package bundles that corpus
# (see NOTICE). An older textstat that does not use NLTK needs none of this.
try:
    import nltk
    import nltk.corpus
except ImportError:  # pragma: no cover - textstat without NLTK
    nltk = None
_CMUDICT_ZIP = resources.files("writing_au").joinpath("data/nltk_data/corpora/cmudict.zip")
_lock = threading.Lock()


class _BundledCmudict:
    """Stands in for ``nltk.corpus.cmudict``, reading the bundled zip."""

    @staticmethod
    @lru_cache(maxsize=1)
    def dict() -> dict[str, list[list[str]]]:
        """Pronunciations by lower-case word. Each line is ``WORD number PHONEME...``."""
        words: dict[str, list[list[str]]] = {}
        with _CMUDICT_ZIP.open("rb") as f, zipfile.ZipFile(f) as z:
            for line in z.read("cmudict/cmudict").decode("utf-8").splitlines():
                if pieces := line.split():
                    words.setdefault(pieces[0].lower(), []).append(pieces[2:])
        return words


@contextmanager
def _bundled_dictionary_only() -> Iterator[None]:
    """Make textstat count with the bundled dictionary and nothing else.

    Putting the bundled copy on NLTK's search path is not enough. textstat does not recognise it as a zip and downloads
    another into the user's home directory, which NLTK then prefers, so the result depends on the machine. NLTK also
    refuses a dictionary in a group-writable directory, which is how a package installs under umask 002. NLTK is put
    back afterwards for anything else in the process.
    """
    if nltk is None:  # pragma: no cover - textstat without NLTK
        yield
        return
    with _lock:
        corpus, download = nltk.corpus.cmudict, nltk.download
        nltk.corpus.cmudict, nltk.download = _BundledCmudict, lambda *args, **kwargs: False
        try:
            yield
        finally:
            nltk.corpus.cmudict, nltk.download = corpus, download


def _year_level(grade: float) -> str:
    """Map a US-equivalent grade level to an Australian school year label."""
    if grade < 1:
        return "Foundation (Prep/Kindergarten)"
    if grade > 12:
        return "Tertiary / adult"
    return f"Year {round(grade)}"


def get_reading_level(text: str) -> dict:
    """Calculate the Australian school year level for ``text``.

    Returns the Flesch-Kincaid grade, the equivalent Australian year level, an
    approximate reading age, and supporting metrics. All values are
    deterministic for a given input.
    """
    text = text or ""
    if not text.strip():
        return {
            "australian_year_level": None,
            "reading_age_years": None,
            "flesch_kincaid_grade": None,
            "flesch_reading_ease": None,
            "metrics": {"sentences": 0, "words": 0, "syllables": 0},
            "note": "No text provided.",
        }

    with _bundled_dictionary_only():
        fk_grade = textstat.flesch_kincaid_grade(text)
        ease = textstat.flesch_reading_ease(text)
        metrics = {
            "sentences": textstat.sentence_count(text),
            "words": textstat.lexicon_count(text),
            "syllables": textstat.syllable_count(text),
        }
    # Grade can go negative for trivial text; clamp for reporting.
    grade = max(fk_grade, 0.0)

    return {
        "australian_year_level": _year_level(grade),
        # Reading age tops out at adult (~18); beyond that it is not meaningful.
        "reading_age_years": round(min(grade, 13) + 5),
        "flesch_kincaid_grade": round(fk_grade, 1),
        "flesch_reading_ease": round(ease, 1),
        "metrics": metrics,
        "note": (
            "Flesch-Kincaid grade is a US grade level; Australian year levels "
            "align approximately 1:1. Reading age is grade + 5 years."
        ),
    }

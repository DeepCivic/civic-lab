"""Australian English spelling checks.

Two kinds of issue are reported:

  * ``americanism`` - a word spelled the American way that has an Australian
    equivalent (color -> colour, organize -> organise). These are detected with
    a curated map plus reliable suffix rules, each verified against the en_AU
    Hunspell dictionary so we never suggest a non-word.
  * ``misspelling`` - a word in neither en_AU dictionary nor
    ``australian_words.txt``. Suggestions come from Hunspell and that list.

Two releases of the en_AU Hunspell dictionary are bundled, and a word is right if
either has it. The 2026 release adds about 1,000 newer words (lockdown, endnote)
but drops about 200 good ones (among, enquiry, percent), so neither will do alone.
Spelling decisions are deterministic and offline.
"""

from __future__ import annotations

import re
from difflib import get_close_matches
from functools import lru_cache
from pathlib import Path

from spylls.hunspell import Dictionary

from .grammar import _JOINED_RE

_HERE = Path(__file__).parent
# The 2020 release first: suggestions come from it.
_DICT_PATHS = (_HERE / "dictionaries" / "en_AU" / "index", _HERE / "dictionaries" / "en_AU-2026" / "index")

# Common American spellings with no simple suffix rule -> Australian form.
_AMERICANISMS = {
    "color": "colour", "colors": "colours", "colored": "coloured",
    "coloring": "colouring", "honor": "honour", "honors": "honours",
    "honored": "honoured", "favor": "favour", "favors": "favours",
    "favorite": "favourite", "favorites": "favourites", "labor": "labour",
    "neighbor": "neighbour", "neighbors": "neighbours", "behavior": "behaviour",
    "behaviors": "behaviours", "flavor": "flavour", "flavors": "flavours",
    "humor": "humour", "rumor": "rumour", "vapor": "vapour", "harbor": "harbour",
    "odor": "odour", "armor": "armour", "vigor": "vigour", "savior": "saviour",
    "endeavor": "endeavour", "splendor": "splendour", "rigor": "rigour",
    "center": "centre", "centers": "centres", "centered": "centred",
    "theater": "theatre", "theaters": "theatres", "liter": "litre", "liters": "litres", "fiber": "fibre",
    "fibers": "fibres", "caliber": "calibre", "somber": "sombre",
    "catalog": "catalogue", "catalogs": "catalogues", "dialog": "dialogue",
    "analog": "analogue", "defense": "defence", "offense": "offence",
    "pretense": "pretence", "gray": "grey", "plow": "plough", "mold": "mould", "smolder": "smoulder",
    "aluminum": "aluminium", "program": "program", "jewelry": "jewellery",
    "donut": "doughnut",
    "skeptical": "sceptical", "skeptic": "sceptic", "pajamas": "pyjamas",
    "maneuver": "manoeuvre", "fetus": "foetus", "esophagus": "oesophagus",
    "cozy": "cosy", "mustache": "moustache", "airplane": "aeroplane",
}
# A few of the above (e.g. "program") are valid in both; drop self-maps.
_AMERICANISMS = {k: v for k, v in _AMERICANISMS.items() if k != v}

# Capitalised, these are names: the Australian Labor Party, Dr Gray.
_NAMES = {"Labor", "Gray"}

# The -ize/-ise rule would turn these into "prise", a different word.
_NOT_IZE_VERBS = {"prize", "prizes", "prized", "prizing"}

# Spellings that are right in Australia for one meaning and American for another. Each is flagged only where the words
# just before it settle which is meant: "a license" is a noun (licence), but "to license" is correct. Some American
# uses go unflagged, because a wrong correction is worse than a missed one. "check", "draft" and "curb" are not here:
# the words before them don't settle it.
_POSSESSIVE = r"(?:your|my|our|their|his|her|its|\w+['’]s)"
_IN_CONTEXT = {word: (re.compile(before + r"\s+$", re.IGNORECASE if ignore_case else 0), australian)
               for word, before, ignore_case, australian in (
    ("license", rf"\b(?:a|the|this|each|every|no|any|{_POSSESSIVE})", True, "licence"),
    # Lower case only: "Should practice change ..." is a question about the noun.
    ("practice", r"\b(?:must|will|can|could|should|would|shall|may|might|cannot)(?:\s+not)?", False, "practise"),
    ("meter", r"(?:\b\d[\d,.]*|\b(?:square|cubic))", True, "metre"),
    ("meters", r"(?:\b\d[\d,.]*|\b(?:square|cubic))", True, "metres"),
    ("tire", rf"\b(?:a|the|each|every|flat|spare|{_POSSESSIVE})", True, "tyre"),
    ("tires", rf"\b(?:the|flat|spare|{_POSSESSIVE})", True, "tyres"),
)}

_WORD_RE = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*")

# GST, NSW, SMEs. Longer runs of capitals are still looked up, since they are more often a word in capitals.
_ABBREVIATION_RE = re.compile(r"[A-Z]{2,6}s?")
# AusTender, macOS, eInvoicing: a capital after a small letter is a coined name.
_COINED_NAME_RE = re.compile(r"[a-z][A-Z]")
# Hunspell tries every way of splitting at the hyphens, so its time doubles with each one. Past this many, the parts
# are looked up one by one.
_MAX_HYPHENS = 8
# No word either dictionary can build is this long, and looking one up takes time that grows with the square of its length.
_MAX_LETTERS = 100
# Right before a hyphen, though not words alone: "pre-approved", "de-identify".
_PREFIXES = {"anti", "bi", "co", "de", "inter", "intra", "micro", "mid", "multi", "non", "post", "pre", "re", "semi", "sub"}


@lru_cache(maxsize=1)
def _dictionaries() -> tuple[Dictionary, ...]:
    return tuple(Dictionary.from_files(str(p)) for p in _DICT_PATHS)


@lru_cache(maxsize=1)
def _australian_words() -> frozenset[str]:
    lines = (_HERE / "australian_words.txt").read_text(encoding="utf-8").splitlines()
    return frozenset(w for line in lines if not line.startswith("#") for w in line.split())


def _in_dict(word: str) -> bool:
    if word.count("-") > _MAX_HYPHENS:
        return all(_in_dict(p) for p in word.split("-"))
    if any(len(p) > _MAX_LETTERS for p in word.split("-")):
        return False
    forms = (word, word.lower(), word.capitalize())
    if any(d.lookup(f) for d in _dictionaries() for f in forms):
        return True
    # Not capitalize(): a name in this list is right only with its capital.
    return any(f in _australian_words() for f in (word, word.lower())) or (word.isupper() and word.capitalize() in _australian_words())


@lru_cache(maxsize=4096)
def _suggestions(word: str) -> tuple[str, ...]:
    """Slow, so kept for a word that comes up again, and not tried for a run of letters longer than any real word."""
    if len(word) > 40 or word.count("-") > _MAX_HYPHENS:
        return ()
    # Hunspell doesn't know the list's words, so "welbeing" would get only "welling". Sorted, so ties always fall the same way.
    close = get_close_matches(word, sorted(_australian_words()), n=2, cutoff=0.88)
    return tuple(dict.fromkeys([*close, *_dictionaries()[0].suggest(word)]))[:5]


def _heading_words(text: str) -> set[int]:
    """The offset of each word in a line of three or more words all in capitals, where GST and TEH look alike."""
    offsets: set[int] = set()
    for line in re.finditer(r"[^\n]+", text):
        if line.group().isupper():
            words = [m.start() for m in _WORD_RE.finditer(text, line.start(), line.end())]
            offsets.update(words if len(words) >= 3 else ())
    return offsets


def _is_right(word: str, heading: bool) -> bool:
    # Only the last "'s" of "a's's's" can be part of a word, so the rest go at once and not one call deeper for each.
    end = len(word)
    while end > 4 and word[end - 2] in "'’" and word[end - 1] in "sS" and word[end - 4] in "'’" and word[end - 3] in "sS":
        end -= 2
    word = word[:end]
    if _in_dict(word):
        return True
    if len(word) > 2 and word[-2] in "'’" and word[-1] in "sS":  # Centrelink's
        return _is_right(word[:-2], heading)
    if "-" in word:
        *first, last = word.split("-")
        return all(p.lower() in _PREFIXES or _is_right(p, heading) for p in first) and _is_right(last, heading)
    return bool(_COINED_NAME_RE.search(word) or (not heading and _ABBREVIATION_RE.fullmatch(word)))


def _americanism_suggestion(word: str, before: str = "") -> str | None:
    """Return the Australian spelling if ``word`` is a recognised americanism.

    ``before`` is the text leading up to the word. Uses the curated map first, then
    the words that depend on context, then -ize/-yze suffix rules. Every candidate is
    verified against the dictionary so we never produce a non-word.
    """
    lower = word.lower()
    if lower in _IN_CONTEXT:
        settles_it, australian = _IN_CONTEXT[lower]
        return _match_case(word, australian) if settles_it.search(before) else None
    if lower in _AMERICANISMS:
        return _match_case(word, _AMERICANISMS[lower])

    # Suffix rules: organize->organise, analyze->analyse, and inflections.
    suffix_rules = (
        ("ization", "isation"), ("izations", "isations"), ("izable", "isable"),
        ("ize", "ise"), ("izes", "ises"), ("ized", "ised"),
        ("izing", "ising"), ("izer", "iser"), ("izers", "isers"),
        ("yze", "yse"), ("yzes", "yses"), ("yzed", "ysed"), ("yzing", "ysing"),
    )
    for us, au in suffix_rules:
        if lower.endswith(us):
            candidate = lower[: -len(us)] + au
            if _in_dict(candidate):
                return _match_case(word, candidate)
    return None


def _match_case(original: str, replacement: str) -> str:
    if original.isupper():
        return replacement.upper()
    if original[:1].isupper():
        return replacement.capitalize()
    return replacement


def check_spelling(text: str, suggest_for: int | None = None) -> dict:
    """Validate ``text`` against Australian English spelling.

    Returns a list of issues, each with the offending word, its character
    offset, a category (``americanism`` or ``misspelling``) and suggestions.

    ``suggest_for`` limits how many different misspelled words get suggestions, which
    take about 500 times as long as finding the word. Every one is still flagged, and
    ``note`` says when the limit was reached.
    """
    text = text or ""
    issues = []
    suggested: set[str] = set()
    left_out = False
    # Web addresses, email addresses and file names are not words. Blanked, so every offset stays the same.
    words_only = _JOINED_RE.sub(lambda m: " " * len(m.group()), text)
    headings = _heading_words(text)
    for match in _WORD_RE.finditer(words_only):
        word = match.group()
        # Checked here because the dictionary lacks "Labor" and "prized", so they would come back as misspellings.
        if word in _NAMES or word.lower() in _NOT_IZE_VERBS:
            continue

        american = _americanism_suggestion(word, text[max(0, match.start() - 40):match.start()])
        if american is not None:
            issues.append({
                "word": word,
                "offset": match.start(),
                "category": "americanism",
                "suggestions": [american],
                "message": f"American spelling; use Australian '{american}'.",
            })
            continue

        if _is_right(word, match.start() in headings):
            continue

        if suggest_for is None or len(suggested) < suggest_for:
            suggested.add(word)
        left_out = left_out or word not in suggested
        issues.append({
            "word": word,
            "offset": match.start(),
            "category": "misspelling",
            "suggestions": list(_suggestions(word)) if word in suggested else [],
            "message": f"'{word}' is not in the Australian English dictionary.",
        })

    result = {
        "ok": not issues,
        "issue_count": len(issues),
        "issues": issues,
    }
    if left_out:
        result["note"] = f"Only the first {suggest_for} different misspelled words have suggestions. The others were not looked up."
    return result

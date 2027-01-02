"""Grammar, punctuation and usage checks.

Three layers, all deterministic:

  * Phrase corrections - 500+ curated non-standard phrases (idioms, eggcorns,
    usage errors) ported from Harper's ``phrase_set_corrections`` rule set,
    and a few common ones it lacks.
  * Indefinite article - dialect-aware "a"/"an" detection ported from Harper
    (handles initialisms, acronyms, and Australian pronunciation).
  * Mechanical rules - high-precision regex checks for repeated words, spacing,
    punctuation and capitalisation.

This is rule/data-driven, not a statistical parser. POS-tagger-dependent checks
(e.g. noun/verb confusion) are out of scope.
"""

from __future__ import annotations

import json
import re
from bisect import bisect_right
from importlib import resources

from .indefinite_article import CONSONANT, EITHER, VOWEL, starts_with_vowel_sound

# Generated from Harper by tools/generate_phrase_data.py; data/phrases.json records the commit it was read at.
PHRASE_CORRECTIONS: dict[str, list[str]] = json.loads(
    resources.files("writing_au").joinpath("data/phrases.json").read_text(encoding="utf-8"))["phrases"]

_DIALECT = "australian"

# One alternation over all bad phrases, longest first so the most specific
# phrase wins at any given position.
# Left out, because each has a correct use: "it is now a day late", "then arose the question whether", "there has arisen
# the question of costs".
_NOT_USED = {"now a day", "arose the question", "arisen the question"}
_PHRASE_KEYS = sorted(PHRASE_CORRECTIONS.keys() - _NOT_USED, key=lambda k: (-len(k), k))
_PHRASE_RE = re.compile(
    r"(?<![A-Za-z])(?:"
    + "|".join(r"\s+".join(re.escape(tok) for tok in key.split(" ")) for key in _PHRASE_KEYS)
    + r")(?![A-Za-z])",
    flags=re.IGNORECASE,
)

# Common mistakes Harper's set lacks. Each pattern takes in enough of the words around it to leave correct uses alone:
# "list a case and point out the error", "one in the same street", "when rates peaked our interest costs fell", "tow the
# line of barges".
_POSSESSIVE = r"(?:my|your|our|their|his|her|its|\w+['’]s)"
_MONEY = "rates?|costs?|bills?|payments?|repayments?|expenses?|income|charges?|earnings|liabilit(?:y|ies)"
_MORE_PHRASES = [(re.compile(rf"(?<![A-Za-z])(?:{pattern})(?![A-Za-z])", re.IGNORECASE), right) for pattern, right in (
    (r"all\s+intensive\s+purposes", "all intents and purposes"),
    (r"a\s+case\s+and\s+point(?!\s+(?:(?:out|to|at|in)\b|\d))", "a case in point"),
    (r"one\s+in\s+the\s+same(?=\s*(?:[.,;:!?)]|$))", "one and the same"),
    (r"deep[\s-]seeded", "deep-seated"),
    (r"tow(?P<end>s|ed|ing)?\s+the\s+line(?!\s+(?:of|behind|astern|ashore)\b)", r"toe\g<end> the line"),
    (rf"peaked\s+(?P<whose>{_POSSESSIVE})\s+(?P<what>interest(?!\s+(?:{_MONEY})\b)|curiosity)", r"piqued \g<whose> \g<what>"),
    (r"baited\s+breath", "bated breath"),
)]


# Text where punctuation joins the parts and takes no space: "www.abs.gov.au", "a.b@c.gov.au", "report.pdf", "e.g.",
# "section 4.a". Domains and files are recognised by their endings, because "end.Next" has the same shape.
# The limits on length are the longest each can really be. Without them, a long unbroken run of letters or dots takes time
# that grows with the square of its length, and no other request is answered during a match.
_JOINED_RE = re.compile(
    r"""
      \b[a-z][a-z0-9+.-]{0,63}://\S+                                # URL
    | \b(?:www\.|mailto:)\S+
    | [\w.+-]{1,255}@[\w-]+(?:\.[\w-]+)+                            # email address
    | \b(?:[a-z0-9-]{1,63}\.){1,20}(?:com|org|net|gov|edu|info|io|au|nz|uk)\b(?:/\S*)?
    | (?<!\w)[\w-]{0,255}(?:\.[\w-]{1,255}){0,20}\.(?:txt|pdf|docx?|xlsx?|pptx?|csv|tsv|json|ya?ml|toml|xml|html?|md|py|js|ts|css|sql|sh
        |png|jpe?g|gif|svg|mp[34]|zip|gz|exe|NET)\b                  # file name, or an extension alone
    | (?<![\w.])(?:[A-Za-z]\.)+[A-Za-z]\b                           # e.g. i.e. a.m. U.S.
    | (?<![\w.])\d{1,3}(?:\.\d{1,3})*\.[a-z]\b                     # section 4.a
    """, re.VERBOSE)

# After "e.g.", "a.m." or "U.S." the full stop belongs to the abbreviation, so a small letter may well be right.
_MID_SENTENCE_RE = re.compile(r"(?<![\w.])(?:[A-Za-z]\.){2,}\s+$")


def _excerpt(text: str, start: int, end: int, pad: int = 20) -> str:
    s = max(0, start - pad)
    e = min(len(text), end + pad)
    return ("…" if s > 0 else "") + text[s:e].replace("\n", " ") + ("…" if e < len(text) else "")


def _add(issues, text, rule, message, start, end, suggestion=None):
    issues.append({
        "rule": rule,
        "message": message,
        "offset": start,
        "length": end - start,
        "suggestion": suggestion,
        "excerpt": _excerpt(text, start, end),
    })


def _match_case(matched: str, replacement: str) -> str:
    if matched.isupper() and any(c.isalpha() for c in matched):
        return replacement.upper()
    if matched[:1].isupper():
        return replacement[:1].upper() + replacement[1:]
    return replacement


def _phrase_corrections(issues, text):
    for m in _PHRASE_RE.finditer(text):
        matched = m.group()
        key = re.sub(r"\s+", " ", matched.strip().lower())
        suggestions = PHRASE_CORRECTIONS.get(key)
        if not suggestions:
            continue
        cased = [_match_case(matched, s) for s in suggestions]
        primary = cased[0]
        alts = f" (or {', '.join(repr(c) for c in cased[1:])})" if len(cased) > 1 else ""
        _add(issues, text, "phrase",
             f"Consider '{primary}' instead of '{matched}'.{alts}",
             m.start(), m.end(), suggestion=primary)


def _more_phrases(issues, text):
    for pattern, right in _MORE_PHRASES:
        for m in pattern.finditer(text):
            fixed = re.sub("toeed", "toed", m.expand(right), flags=re.IGNORECASE)
            fixed = _match_case(m.group(), fixed)
            _add(issues, text, "phrase", f"Consider '{fixed}' instead of '{m.group()}'.", m.start(), m.end(), suggestion=fixed)


def _joined_spans(text: str) -> list[tuple[int, int]]:
    return [m.span() for m in _JOINED_RE.finditer(text)]


def _inside(spans: list[tuple[int, int]], pos: int) -> bool:
    """The spans are in order and don't overlap, so only the last one to start by ``pos`` can hold it."""
    i = bisect_right(spans, pos, key=lambda span: span[0])
    return i > 0 and pos < spans[i - 1][1]


def _indefinite_article(issues, text, joined):
    for m in re.finditer(r"(?<![A-Za-z])([Aa]n?)\s+([A-Za-z][A-Za-z0-9'’-]*)", text):
        if _inside(joined, m.start(1)):  # the "a" of "section 4.a"
            continue
        article = m.group(1).lower()
        nxt = re.split(r"[^A-Za-z0-9]", m.group(2))[0] or m.group(2)
        sound = starts_with_vowel_sound(nxt, _DIALECT)
        if sound is None or sound == EITHER:
            continue
        correct = "an" if sound == VOWEL else "a"
        if article != correct:
            _add(issues, text, "a_an",
                 f"Use '{_match_case(m.group(1), correct)}' before '{m.group(2)}'.",
                 m.start(1), m.end(1), suggestion=_match_case(m.group(1), correct))


def _mechanical(issues, text, joined):
    # Repeated word: "the the".
    for m in re.finditer(r"\b(\w+)\s+\1\b", text, flags=re.IGNORECASE):
        _add(issues, text, "repeated_word",
             f"Repeated word '{m.group(1)}'.", m.start(), m.end(), suggestion=m.group(1))

    # "could of" -> "could have".
    for m in re.finditer(r"\b(could|would|should|must|might)\s+of\b", text, flags=re.IGNORECASE):
        verb = m.group(1)
        _add(issues, text, "modal_of",
             f"'{verb} of' should be '{verb} have'.", m.start(), m.end(),
             suggestion=f"{verb} have")

    # Double spaces between words.
    for m in re.finditer(r"\S(  +)\S", text):
        _add(issues, text, "multiple_spaces",
             "Multiple consecutive spaces.", m.start(1), m.end(1), suggestion=" ")

    # Space before punctuation.
    for m in re.finditer(r"(?<!\s)\s+([,.;:!?])", text):
        if _inside(joined, m.start(1)):  # "the .pdf version"
            continue
        _add(issues, text, "space_before_punctuation",
             f"Remove the space before '{m.group(1)}'.", m.start(), m.end(),
             suggestion=m.group(1))

    # Missing space after sentence punctuation (skip decimals like 3.14, and joined text like abs.gov.au).
    for m in re.finditer(r"([,;:!?]|\.(?!\d))([A-Za-z])", text):
        if _inside(joined, m.start()):
            continue
        _add(issues, text, "missing_space_after_punctuation",
             f"Add a space after '{m.group(1)}'.", m.start(), m.end(),
             suggestion=f"{m.group(1)} {m.group(2)}")

    # Repeated punctuation (allow "..." ellipsis).
    for m in re.finditer(r"([!?,;:])\1+|\.{4,}", text):
        _add(issues, text, "repeated_punctuation",
             "Repeated punctuation.", m.start(), m.end(), suggestion=m.group(0)[0])

    # Sentence not starting with a capital letter.
    for m in re.finditer(r"(?:^|[.!?]\s+)([a-z])", text):
        if _MID_SENTENCE_RE.search(text[max(0, m.start(1) - 20):m.start(1)]):
            continue
        _add(issues, text, "sentence_capitalisation",
             f"Sentence should start with a capital letter ('{m.group(1).upper()}').",
             m.start(1), m.end(1), suggestion=m.group(1).upper())


def check_grammar(text: str) -> dict:
    """Run all grammar checks over ``text`` and return found issues."""
    text = text or ""
    issues = []
    _phrase_corrections(issues, text)
    _more_phrases(issues, text)
    joined = _joined_spans(text)
    _indefinite_article(issues, text, joined)
    _mechanical(issues, text, joined)
    issues.sort(key=lambda i: i["offset"])
    return {
        "ok": not issues,
        "issue_count": len(issues),
        "issues": issues,
    }

# Provenance

This server makes legal claims, so you should be able to see where each one comes from. This file covers:
- what the bundled knowledge base holds;
- where each source came from, and how current it is;
- how to check a quotation yourself;
- which parts are judgement rather than source text.

`src/privacy_review_au/data/kb.json` was built on 2 January 2027 and is read-only. The server fetches nothing at run
time, except the opt-in live probe (`probe_deployment`). The build that produces the file is not part of this repository;
[NOTICE](NOTICE) acknowledges the tools it used.

## What it holds

| Part | Count | What each holds |
| --- | --- | --- |
| Rules | 22 | A requirement and what a contravention looks like, with signals, exceptions, remediation, enforcement, commencement and citations |
| Heuristics | 18 | A concern drawn from decided cases, with reasoning, signals, questions to settle first, confidence and citations. Two are marked `confidence: low`; one of them also records an `evidence_gap` |
| Citations | 131 | Source, pinpoint, the proposition, the exact quotation and its anchor. 23 are marked `secondary` (see below) |
| Sources | 54 | Legislation, OAIC determinations, court and tribunal decisions, OAIC media releases and guidance, and one pleading, each with its citation, licence and, where it matters, its status (final, varied, under review, allegations only) |
| APP text | APPs 1 to 13 | Verbatim from Privacy Act Compilation No. 106, including APP 1.7 to 1.9, in force since 10 December 2026 |
| OAIC determinations register | 101 | Title, provisions, catchwords and link, for searching |
| Applicability | | Citations for whether the APPs bind an entity: the small business exemption, the s 6D(4) exceptions, agencies, the Digital ID Act |

`kb_status`, `get_entry`, `get_authority` and `get_app` return all of this.

## Sources and their currency

Legislation as at 2 January 2027. Other sources as at the dates shown.

| Source | Version | Obtained from | Licence |
| --- | --- | --- | --- |
| Privacy Act 1988 (Cth) | Compilation No. 106 (C2026C00575), in force 1 January 2027 to 2 December 2027 | Federal Register of Legislation | CC BY 4.0 |
| Privacy and Other Legislation Amendment Act 2024 | As made | Federal Register of Legislation | CC BY 4.0 |
| Privacy Regulations 2025; Agencies APP Code 2017; TFN Rule 2015 | Current | Federal Register of Legislation | CC BY 4.0 |
| Digital ID Act 2024; SOCI Act 2018; TIA Act 1979; Cyber Security Act 2024 | Current compilations | Federal Register of Legislation | CC BY 4.0 |
| Court and tribunal decisions | Open Australian Legal Corpus v7.1.0 (to March 2025) | Isaacus, via Hugging Face | CC BY 4.0 as a collection; each decision keeps its court's terms |
| OAIC determinations register | 101 privacy determinations to June 2026 | OAIC website | CC BY 4.0 |
| OAIC determinations, full text | Clearview, 7-Eleven, IRE, Optus | OAIC website | CC BY 4.0 |
| OAIC media releases and guidance | 23 documents to November 2026 | OAIC website | CC BY 4.0 |
| NSW tribunal decisions; PPIP Act 1998 (NSW) | Open Australian Legal Corpus v7.1.0 | Isaacus, via Hugging Face | Decisions: NSW Caselaw terms. Act: CC BY 4.0. Short quotations only, used by analogy to APP 11 |

The Open Australian Legal Corpus has not been re-released since March 2025. Later decisions are included only where the
OAIC published them. [NOTICE](NOTICE) gives each publisher's terms in full.

**Secondary citations.** Where a decision's own text was not available to quote, the quotation comes from the OAIC's
published summary or statement. Those 23 citations are marked `secondary` and name the document quoted. Eight decisions
are cited only this way:
- [2025] FCA 1224 (Australian Clinical Labs) and [2026] ARTA 130 (Bunnings), whose full text could not be retrieved;
- six OAIC determinations: Flight Centre [2020] AICmr 57, Uber [2021] AICmr 34, Australian Federal Police [2021] AICmr
  74, Kmart [2025] AICmr 155, Vinomofo [2025] AICmr 175 and Monash IVF [2026] AICmr 40.

**Not redistributed.** Full source texts are not in this repository. Some may not be republished: the High Court judgment
is quoted briefly only, and NSW Caselaw asks that decisions be kept out of search-engine indexing.

## How to check a quotation

Each citation carries an `anchor`: a `source_hash` (the SHA-256 of the source record's id and text) and the character
`start` and `end` of the quotation in that text. Open the source's URL, find the pinpoint, and the quotation is there word
for word. The only differences are normalised quotation marks, dashes and spaces.

The build fails if any quotation is not found verbatim in its source, and it checks each paragraph pinpoint against the
source's paragraphs. This package's tests (`tests/test_kb.py`) check the compiled file:
- every citation is verified;
- every heuristic has an authority, or is flagged low confidence;
- nothing is quoted that may not be redistributed.

## What is judgement, not data

DeepCivic writes the rules and heuristics from the legislation and decisions, with AI tools helping to draft them, under
four authoring rules:
- a rule cites the legislative text it applies;
- a heuristic cites at least one decided authority, or declares low confidence;
- a quotation must appear in its source, from the decision itself in preference to a summary;
- each authority records its status.

These parts of the server code are reasoned choices. Review them before relying on them:

- **The levels** (`src/privacy_review_au/review.py`): when a finding is critical, high or a caution.
- **The decided-case patterns** (`src/privacy_review_au/precedents.py`): which decision a finding is matched to, the
  condition that must be visible, and the fact patterns. A pattern counts only if its decision is final, checked at run
  time against the source's recorded status.
- **The observation kinds and document phrases** (`src/privacy_review_au/observations.py`).
- **The detectors and their severities** (`src/privacy_review_au/scan/detectors.py`).
- **The threshold questions and outcome logic** (`src/privacy_review_au/threshold.py`).

[docs/sources-and-limits.md](docs/sources-and-limits.md) says what the knowledge base does not cover.

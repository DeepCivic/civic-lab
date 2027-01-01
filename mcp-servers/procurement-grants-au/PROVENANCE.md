# Provenance

This server quotes the Commonwealth's rules, so you should be able to see where every passage comes from. This file
covers:
- what the bundled knowledge base holds;
- where each source came from, how current it is, and its licence;
- how to check a passage yourself;
- what is left out;
- which parts are judgement rather than source text.

`src/procurement_grants_au/data/kb.json` (schema `procurement-grants-au/kb@2`) is generated, never edited by hand, and is
read-only. Its `as_at` date is 1 January 2027, the latest retrieval among its sources. The server fetches nothing at
run time and calls no model. The build that produces the file is not part of this repository.

## What it holds

| Part | Count | What each holds |
| --- | --- | --- |
| Sources | 68 | Title, publisher, URL, retrieval date, licence and the basis for it, hashes of the text used, and for legislation the register id and in-force dates |
| Passages | 19,015 | Verbatim text, its SHA-256, its citation, where it sits in its source, labels with the rule behind each, figures, defined terms and reading level |
| Question-and-answer pairs | 20 | A question and the passages that answer it; the answer is the passages, never prose. Each was reviewed by a person |
| Parameters | 24 | Thresholds and time limits for each issue of the rules, each tied to the passage that states it |
| Glossary | 313 | Defined terms, each with the passage that defines it |
| Entities | | PGPA Rule section 30 and Schedule 1 |
| Attribution | 68 | The wording each source asks for |

`dataset_status` lists every source; `attribution` returns each one's wording.

## Sources and their currency

| Publisher | Documents | Passages | Retrieved | Licence |
| --- | --- | --- | --- | --- |
| Commonwealth of Australia, from the Federal Register of Legislation: the CPRs (17 November 2025 issue, and the 1 July 2024 issue for earlier contracts), the CGRPs 2024, the PGPA Act and Rule and three amending rules, the GPJR Act | 9 | 6,758 | 4, 16 and 18 December 2026; the 2024 CPRs on 15 September 2024 | CC BY 4.0; **the CGRPs are CC BY-NC 4.0** |
| Department of Finance: Resource Management Guides, the Contract Management Guide, the Supplier Code of Conduct, the grant agreements and their guides, the grant opportunity guidelines templates, model accountable authority instructions, model clauses, a Procurement Policy Note and related pages | 53 | 11,199 | 4, 5, 10, 18 and 24 December 2026; 1 January 2027 | CC BY 4.0 |
| Department of the Treasury: the Shadow Economy procurement connected policy and its model clauses | 2 | 371 | 5 December 2026 | CC BY 4.0 |
| Department of Employment and Workplace Relations: the Australian Skills Guarantee procurement connected policy | 2 | 638 | 5 December 2026 | CC BY 4.0 |
| Department of Climate Change, Energy, the Environment and Water: the Environmentally Sustainable Procurement Policy and its application guide | 2 | 49 | 10 and 24 December 2026 | CC BY 4.0 |

Each source's `retrieved` date is the exact one; the table rounds it to the publisher. Text is only as current as that
date. The PGPA Rule compilation held is recorded by the Federal Register as in force until 1 January 2027. The rules
that add 25 corporate Commonwealth entities to section 30 from that day are held as their own source, and `rules_in_force`
applies them by date. Finance's new supplier payment times, from the same day, are in the four parts of RMG 417 and the Procurement Policy Note that sets them, each held as its own source. Two other
guides still give the earlier times; see the README's limits.

**Where a licence comes from.** Six documents state their own licence (both issues of the CPRs, the CGRPs, the Contract
Management Guide and the Shadow Economy and Skills Guarantee policies). For the other 62, the licence is the publisher's
site notice, because the document states none. Each source records which (`licence_basis`).

**Attribution.** The Federal Register's own wording is used for the 9 legislative texts, and the publisher's for 53
documents. The other 6 use the standard attribution (title, publisher, source, licence), because no wording of the
publisher's own is recorded for them. [NOTICE](NOTICE) gives the terms in full. The Commonwealth Coat of Arms and agency
logos are not reproduced.

## How to check a passage

Each passage carries its citation (for example `CPR 9.7` or `RMG 411 § Features of a grant`) and its source's URL. Open
the URL, find the citation, and the passage is there word for word. Nothing is paraphrased.

Each passage also records:
- `sha256`, the hash of its text as shipped;
- `anchor`, where it sits in its source's text: a segment and a character span, or a table, row and columns.

The source's `text_sha256` identifies the text the anchors refer to. The build fails if:
- a passage's hash does not match its text, or its anchor points at another version of its source;
- a figure is not where the passage records it;
- a source has no verified licence;
- a question-and-answer pair is unreviewed, or a passage it answers with does not ship;
- a parameter's quotation is in no shipped passage.

A glossary entry whose defining text does not ship is left out.

## What is left out

- Text read by optical character recognition.
- Table cells whose words ran together when the document was read.
- The blank fields of templates and forms. The rules those documents state are included.
- Contents-page lines, page numbers and website button text.
- Any passage containing an email address.
- The Indigenous Procurement Policy, which is not in this release.
- Any entity's own procurement policy or accountable authority instructions, state and territory rules, and audit
  reports.

## What is judgement, not data

These parts are reasoned choices. Review them before relying on them:

- **The labels** on each passage (function, modality, domains, stages, process, audience). They come from fixed rules over
  the text, and each names its rule (`label_rules`). None has been reviewed by a person.
- **The question-and-answer pairs**: each question, and which passages answer it. A person reviewed every pair (19 on
  10 December 2026 and one, whose source had changed, on 25 December 2026).
- **The guided tools' passage sets** (`read_notice`, `grant_requirements`, `procurement_or_grant`, `who_can_commit`,
  `complaint_paths`, `your_obligations`, `after_award`): which passages each shows, and in what order.
- **The calculations** (`src/procurement_grants_au/compute.py`): `which_rules_apply`, `rules_in_force` and `deadline` do
  arithmetic over quoted figures and dates. A deadline is counted in days from the day after the event. Whether a weekend
  or public holiday moves the last day is not decided.

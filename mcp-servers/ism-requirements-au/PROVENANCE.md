# Provenance

Where the bundled knowledge base comes from, under what terms, and how to check it.

`src/ism_requirements_au/data/kb.json` was built on 14 December 2026 and is read-only. The server fetches nothing at run
time. The build that produces it is not part of this repository.

## Sources

| Layer | What it holds | Source | Licence |
| --- | --- | --- | --- |
| Controls | 1,143 controls and 49 principles: statement (verbatim), revision, update month, applicability at each classification, Essential Eight maturity level | ASD, ISM OSCAL catalog and resolved baseline profiles, v2026.09.4 | CC BY 4.0 |
| Essentials | 58 enterprise IT actions, with principle, domains and 113 cross-referenced controls | ASD, Essentials for enterprise IT | CC BY 4.0 |
| Obligations | PSPF Release 2026 sections 13 to 15 and Direction 002-2026, paraphrased, with short verified quotations | Department of Home Affairs | CC BY 3.0 AU |
| Guidance | 9 short anchored quotations on implementation | ASD: the Essentials for enterprise IT workbook; Engaging with artificial intelligence; Implementing multi-factor authentication; Hardening Microsoft Windows 10 workstations. NIST: SP 800-161 Rev. 1 Update 1; SP 800-45 Version 2 | CC BY 4.0; public domain |
| References | OWASP ASVS 5.0, Top 10, Proactive Controls, GenAI and Agentic Top 10, by id and link only | OWASP Foundation | CC BY-SA 4.0, not reproduced |
| Crosswalk | AESCSF v2 practice ids only | AEMO | Not stated; ids only |

`kb_status` (or the `sources` section of `kb.json`) lists each source with its URL and licence.

## How the text is checked

- Control text is copied from the OSCAL catalog, never retyped. The build fails if a rule names a control that does not exist.
- Each control's applicability at each classification is checked against ASD's resolved baseline profiles. The build fails
  if they disagree.
- Each quotation records the SHA-256 of its source passage and its start and end offsets. The build fails if the quotation
  is not a literal substring of that passage. Quotations that only repeat ISM text are left out.

## What is written by hand

The 29 rules, 12 heuristics and 8 authorisation preconditions are authored by DeepCivic. Each pairs a verbatim control
with what non-conformance looks like in a repository, the fidelity of that evidence, a lifecycle phase from the ISM's
risk management framework, and remediation. They are judgement, not source text: review them before relying on them.
[docs/rules.md](docs/rules.md) lists each one.

## Gaps in the data

- **PSPF requirement numbers.** Requirements are cited by section. Only requirement 0098 is cited by number, because its
  source states it.
- **Guidance quotations** were selected by relevance, not curated control by control. Only 6 of the 29 rules and 2 of the
  12 heuristics have one. Treat them as pointers to the source.
- **Essential Eight strategy.** The OSCAL data gives the maturity level, not the strategy name. The strategy appears only on
  rules where it was authored.
- **One ISM release.** Only v2026.09.4 is bundled. The ISM is released quarterly; a new release means rebuilding the
  controls layer and reviewing every rule whose controls changed.
- **Not bundled:** ANAO material and court proceedings.

# Provenance

Where the bundled knowledge base comes from, under what terms, and how to check it.

`src/ism_requirements_au/data/kb.json` was built on 24 December 2026 and is read-only. The server fetches nothing at run
time. The build that produces it is not part of this repository.

## Sources

| Layer | What it holds | Source | Licence |
| --- | --- | --- | --- |
| Controls | 1,179 controls and 49 principles: statement (verbatim), revision, update month, applicability at each classification, Essential Eight maturity level | ASD, ISM OSCAL catalog and resolved baseline profiles, v2026.12.18; Essential Eight levels from the v2026.09.4 profiles (see [gaps](#gaps-in-the-data)) | CC BY 4.0 |
| Essentials | 58 enterprise IT actions, with principle, domains and 88 cross-referenced controls | ASD, Essentials for enterprise IT | CC BY 4.0 |
| Obligations | PSPF Release 2026 sections 13 to 15 and Direction 002-2026, paraphrased, with short verified quotations | Department of Home Affairs | CC BY 3.0 AU |
| Guidance | 12 short anchored quotations on implementation | ASD: the Essentials for enterprise IT workbook; Engaging with artificial intelligence; Careful adoption of agentic AI services; Hardening Microsoft Windows 10 workstations; Hardening Microsoft Windows 11 workstations. CISA with partners including ASD: 2026 Minimum Elements for a Software Bill of Materials (SBOM). NIST: SP 800-45 Version 2 | CC BY 4.0; public domain |
| References | OWASP ASVS 5.0, Top 10, Proactive Controls, GenAI and Agentic Top 10, by id and link only | OWASP Foundation | CC BY-SA 4.0, not reproduced |
| Crosswalk | AESCSF v2 practice ids only | AEMO | Not stated; ids only |

`kb_status` (or the `sources` section of `kb.json`) lists each source with its URL and licence.

## How the text is checked

- Control text is copied from the OSCAL catalog, never retyped. The build fails if a rule names a control that does not exist.
- Each control's applicability at each classification is checked against ASD's resolved baseline profiles. The build fails
  if they disagree.
- Each quotation records the SHA-256 of its source passage and its start and end offsets. The build fails if the quotation
  is not a literal substring of that passage. Quotations that only repeat ISM text are left out.

## What DeepCivic writes

The 29 rules, 12 heuristics and 8 authorisation preconditions are authored by DeepCivic, with AI tools helping to draft
them. Each pairs a verbatim control with what non-conformance looks like in a repository, the fidelity of that evidence,
a lifecycle phase from the ISM's risk management framework, and remediation. They are judgement, not source text: review
them before relying on them. [docs/rules.md](docs/rules.md) lists each one.

## Gaps in the data

- **PSPF requirement numbers.** Requirements are cited by section. Only requirement 0098 is cited by number, because its
  source states it.
- **Guidance quotations** were selected by relevance, not curated control by control. Only 7 of the 29 rules and 3 of the
  12 heuristics have one. Treat them as pointers to the source.
- **Essential Eight levels.** ASD published no Essential Eight mapping with the December 2026 ISM: v2026.12.18 has no
  Essential Eight profiles, and ASD's December annex template has no maturity level columns. The levels here are from
  v2026.09.4, on the controls that v2026.12.18 still has. The 25 withdrawn controls that carried a level, mostly on
  patching and vulnerability scanning, are gone, and the controls that replaced them carry none.
- **Essential Eight strategy.** The OSCAL data gives the maturity level, not the strategy name. The strategy appears only on
  rules where it was authored.
- **One ISM release.** Only v2026.12.18 is bundled. The ISM is released quarterly; a new release means rebuilding the
  controls layer and reviewing every rule whose controls changed.
- **Not bundled:** ANAO material and court proceedings.

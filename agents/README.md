# civic-lab agent rules

- **[../AGENTS.md](../AGENTS.md)**: always loaded. The invariant, layout, commands, boundaries
- **[rules/](rules/)**: one rule per file, read on demand

`AGENTS.md` stays short because it costs context on every request. Everything else is
reachable by link.

## Rules index

Sections are defined in [`rules/_sections.md`](rules/_sections.md). The section ID is the
filename prefix.

### Controls (CRITICAL)

- [controls-never-adjudicate-with-llm](rules/controls-never-adjudicate-with-llm.md): a model may write a check, never decide one

### Provenance (CRITICAL)

- [provenance-pin-exactly](rules/provenance-pin-exactly.md): exact versions for tools and data sources, or none at all
- [provenance-record-upstream](rules/provenance-record-upstream.md): source, version and licence for third-party content

### Quality (HIGH)

- [quality-claims-need-receipts](rules/quality-claims-need-receipts.md): never assert what you did not check
- [quality-small-diffs](rules/quality-small-diffs.md): keep changes reviewable
- [quality-comments-explain-why](rules/quality-comments-explain-why.md): comment intent, not mechanics

### Testing (HIGH)

- [testing-assert-both-directions](rules/testing-assert-both-directions.md): every detector needs a case it must stay silent on
- [testing-document-false-positives](rules/testing-document-false-positives.md): undocumented noise gets suppressed

### Reporting (HIGH)

- [reporting-not-run-is-not-clean](rules/reporting-not-run-is-not-clean.md): a check that did not run must say so

### CI (HIGH)

- [ci-never-weaken-a-gate](rules/ci-never-weaken-a-gate.md): fix the finding, not the check

### Reference (LOW)

- [reference-file-locations](rules/reference-file-locations.md): where things live
- [reference-local-dev](rules/reference-local-dev.md): local setup

## Adding a rule

1. Copy [`rules/_template.md`](rules/_template.md) to `rules/{section}-{name}.md`.
2. Use a section prefix that exists in `_sections.md`.
3. Fill in the frontmatter: `title`, `impact`, `tags`.
4. Add it to the index above.
5. State honestly what enforces it. "Review" is an acceptable answer; claiming a check that
   does not exist is not.

Nothing mechanically checks this index yet. A rule missing from it is a rule nobody reads,
so add the entry in the same change.

## Provenance

The rules are adapted from DeepCivic's
[runwAI](https://github.com/DeepCivic/runwAI) at commit
`d73d92294492607443892cd41351b97ef5832581`, rewritten for MCP servers and skills. The layout
(one rule per file, a section registry and a rule template) comes through runwAI from
`calcom/cal.com` at `3894f37e14eae5082770f35ff1fde72110c0e6b6`, MIT licensed. See
[`LICENSE-UPSTREAM`](LICENSE-UPSTREAM).

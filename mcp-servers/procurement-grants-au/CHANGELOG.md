# Changelog

## 0.1.2 (2026-12-31)

- Published to PyPI as `procurement-grants-au`, as well as the Docker image, so an MCP client can run it with `uvx` and no Docker.
- `server.json` description reworded to use the words people search for.
- **`serve --http` starts again.** It crashed at startup on MCP SDK 2.x, which a fresh install now gets. On SDK 1.x it
  started, but with `HOST` set to anything other than loopback it answered 421 to clients using the real hostname.
- README: install from PyPI with `uvx`, and the Docker examples name this version instead of 0.1.0.

## 0.1.1 (2026-12-16)

- `rules_in_force` reads the PGPA Rule s 30 list (prescribed corporate Commonwealth entities) by date, as it already
  read Schedule 1: an entry applies from its `in_force_from` day until its `in_force_to` day, and entries inserted or
  ending after the date given are under `changes_after_this_date`. Each entry now names its `source`. A knowledge base
  whose s 30 entries carry no dates, such as the one bundled, still returns the whole list with its note that
  amendments to s 30 are not tracked by date. No change to the bundled data.

## 0.1.0 (2026-12-14)

First release.

- **Retrieval.** `find_passages` (lexical ranking with label filters), `get_passage` (one passage with its labels,
  figures, cites, defined terms, reading level and neighbours), `ask` (reviewed question-and-answer pairs whose answers
  are passages), `glossary`.
- **Computed.** `which_rules_apply` (buyer type, value, category and date: whether the CPRs bind, the issue, thresholds,
  Divisions 1 and 2, reporting and the Australian-business band), `rules_in_force` (the issues in force on a date, and
  the PGPA Rule's entity lists as at it), `deadline` (a time limit from an event, and the date it falls on).
- **Guided.** `read_notice`, `grant_requirements`, `procurement_or_grant`, `who_can_commit`, `complaint_paths`,
  `your_obligations`, `after_award`: curated passage sets.
- **Housekeeping.** `dataset_status`, `attribution`; the `procurement_question` prompt.
- Knowledge base schema `procurement-grants-au/kb@2`: verbatim passages of the CPRs, the CGRPs, the PGPA Act and Rule,
  the GPJR Act and Commonwealth guidance, with their sources and attribution. Offline, read-only, deterministic.
- `PROVENANCE.md`: each source's version, retrieval date and licence, how to check a passage, what is left out,
  and which parts are judgement.
- Docker image and MCP Registry entry.

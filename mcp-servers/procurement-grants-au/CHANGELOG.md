# Changelog

## 0.1.6 (unreleased)

- **`serve --http` is stateless.** Every request stands on its own, so a host can run several copies or restart one without
  breaking a conversation. Until now a client had to keep its session id and reach the same copy each time.
- **Every tool has a title and says what it does to your data**, so a client can tell which tools only read. All 16 only read.
- No change to the sources or the answers.
- Shorter descriptions in the registry listing and the README.

## 0.1.5 (2027-01-01)

- **Payment cards for amounts under $10,000.** RMG 416 is now a source: when non-corporate Commonwealth entities should pay by card,
  and when they may ask for an invoice instead.
- **The policy behind the new payment times.** The Procurement Policy Note that sets the 10 business days RMG 417 applies is now a
  source.
- **`rules_in_force` with no date now answers as at 1 January 2027**, the data's own date, so it lists all 50 prescribed corporate
  Commonwealth entities. 0.1.4 answered as at 24 December 2026 and listed 25.
- 68 sources, from 66; 19,015 passages, from 18,953; 313 glossary terms, from 309.

## 0.1.4 (2027-01-01)

- **Supplier payment times from 1 January 2027 are held.** RMG 417 sets 10 business days, and its four parts (practice, interest
  on late payments, definitions, questions) are now sources. This closes the gap noted in 0.1.3.
- **The earlier times still apply to earlier contracts.** RMG 417 says contracts and standing offers in place, being negotiated, or
  in approaches to market before 1 January 2027 stay on the previous policy. RMG 206 and the Contract Management Guide still give
  those times. The README's limits say so.
- **RMG 417's "additional information" page is gone.** Finance has withdrawn it, and the four parts replace it.
- 66 sources, from 63; 18,953 passages, from 18,922; 309 glossary terms, from 305. 12 passages that were only the
  word "Part", left over from a heading, are gone.

## 0.1.3 (2027-01-01)

- **25 more corporate Commonwealth entities are covered from 1 January 2027**, when they join PGPA Rule section 30, among them the
  National Disability Insurance Agency, Airservices Australia and Screen Australia. `rules_in_force` lists 25 entities up to
  31 December 2026 and 50 from the next day. Earlier versions list 25 for any date. With no date given it still answers as at the
  data's own date, 24 December 2026, and lists the 25 as changes after it.
- **Sources refreshed to 24 December 2026.** There are 63, one more than before (the rules that make that change). The PGPA
  Rule is the compilation in force from 1 December 2026, and 35 sources have new text or a new address on Finance's rebuilt site.
- **18,922 passages, from 18,972, and 305 glossary terms, from 322.** 448 contents-page lines, page numbers and button labels are
  gone. Finance cut RMG 417 to a short landing page (143 passages to 50), and eight glossary terms went with it.
- **Known gap: supplier payment times.** RMG 417 sets 10 business days from 1 January 2027, on sub-pages not held here. Some
  passages from other guides still give the earlier 20 days, or 5 for e-invoices. The README's limits say where.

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

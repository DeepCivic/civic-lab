# Changelog

## 0.2.0 (2027-01-02)

- **A project can be sent instead of read from disk.** `review_project` and `authorisation_readiness` take `files`, a list of
  paths and contents, in place of `path`, for a server that can't see the project because it is hosted. The same files give the
  same findings either way. Nothing sent is written to disk or kept, so `since` and finding ids in `interrogate` work only
  for reviews by path. A file named without its contents is reported in `coverage.names_sent_without_content`, and a plan
  named that way is `found_unread`, as a PDF is.
- **`serve --http` is stateless.** Every request stands on its own, so a host can run several copies or restart one without
  breaking a conversation. Until now a client had to keep its session id and reach the same copy each time.
- **One request can't stop the server for everyone.** A file of a few kilobytes could be written so that a pattern took hours to
  match, and nobody else was answered meanwhile. Over HTTP, each review of files that were sent now runs in a process of its
  own, two at a time, and is stopped after 35 seconds. The answer then says nothing was reviewed. On MCP SDK 1.x, a review no
  longer makes other callers wait for it to finish.
- **Searching with the same word many times is fast.** A 30 KB query of one word repeated took over 3 seconds, and longer ones took longer. Results are the same.
- **A tracking manifest has a size limit**, counted with its YAML aliases written out: 500,000 items. An entry for every ISM
  control is about 14,000. Aliases still work.
- **Every tool has a title and says what it does to your data**, so a client can tell which tools only read. All 19 only read.
- `path` is now optional, so `entity_type` comes first in the Python functions. Calls over MCP name their arguments and are
  unaffected.
- Shorter descriptions in the registry listing and the README.

## 0.1.2 (2027-01-01)

- Published to PyPI as `ism-requirements-au`, as well as the Docker image, so an MCP client can run it with `uvx` and no Docker.
- `server.json` description reworded to use the words people search for.
- **The bundled ISM is the December 2026 release (OSCAL v2026.12.18):** 1,179 controls and 49 principles. ASD withdrew 30
  controls and added 66, mostly replacing the patching and vulnerability scanning controls with vulnerability response
  ones. `R-PATCH-AUTOMATION`, `H-PATCH-EVIDENCE` and `H-VULN-SCANNING` now cite the new controls and their timeframes.
  A manifest that names a withdrawn control fails `verify`.
- **The new controls have no Essential Eight levels**, because ASD published none with this release. Controls that carried
  one in September keep it. `kb_status` says so in `limits`.
- **The SSP annex uses ASD's December 2026 template**, which has no maturity level columns.
- `NOTICE` and `PROVENANCE.md` list the publications this knowledge base quotes, which have changed.
- **Code and lookalike names no longer count as authorisation documents.** `validators.py` counted as an authorisation to
  operate (ATO), `classpath.py` as a system security plan (SSP) and `incident_response.py` as the plan itself, which
  removed real blockers. Names are now matched as whole words, and only in file types that can hold a document. JSON, YAML
  and XML files must be named after the document themselves; its name on their folder isn't enough.
- **A review that read no files is never ready.** An empty or wrong path could return
  `ready_to_proceed_to_authorisation: true`. It is now `false`, with the reason in `not_assessed`.
- **An unknown `e8_target` in the manifest is an error.** `ml2` or `ML4` was read as no target, which dropped the Essential
  Eight from the results. `ML1`, `ML2`, `ML3`, `none` and leaving it out are accepted.
- **Links can't lead out of the allowed directories.** With `ISM_REQUIREMENTS_AU_ROOTS` set, a symbolic link inside an allowed
  directory was followed wherever it pointed. One that leads outside is now skipped, and listed in
  `coverage.links_outside_allowed_directories`. The default manifest,
  `.ism/controls.yaml`, is checked the same way. With no directories set, links are followed as before.
- **A scan no longer runs a program the scanned directory names.** `git ls-files` obeyed `core.fsmonitor` in the project's
  own `.git/config`, so scanning a directory someone else prepared could run their code. A normal `git clone` doesn't
  carry that file.
- **`serve --http` starts again.** It crashed at startup on MCP SDK 2.x, which a fresh install now gets. On SDK 1.x it
  started, but with `HOST` set to anything other than loopback it answered 421 to clients using the real hostname.
- **A malformed manifest is an error, not a crash.** `mechanism` that is not a mapping, `evidence` that is not a list, and
  an `id` or `classification` that is not text are now reported by `verify`, `track_gaps`, `track_impact` and
  `draft_ssp_annex`. `evidence` given as plain text was read one character at a time.

## 0.1.1 (2026-12-14)

- `server.json` description shortened to the MCP Registry's 100-character limit, which rejected 0.1.0. No change to
  the server or its knowledge base.

## 0.1.0 (2026-12-14)

First release.

- **Review.** `review_project` scans a repository (code, infrastructure-as-code, CI and documents) against 29 rules and 12
  common-assessment-gap heuristics drawn from the ISM, and returns findings at four levels (blocker, gap, plan, info),
  authorisation readiness, inferred Essentials domains, open questions and next steps in lifecycle order. Responses are
  compact by default and page by level; `since` returns only what changed between runs.
- **Applicability and scope.** `assess_applicability` (does the PSPF bind, is Essential Eight Maturity Level Two mandatory, is
  IRAP required, sector overlays) and `scope_system` (applicable controls by guideline and section for the classification).
- **Authorisation preconditions.** `authorisation_readiness` checks for the system security plan and annex, incident response
  plan, continuous monitoring plan, risk management plan, authorisation to operate, register entry and IRAP report.
- **Lookup.** `get_control`, `search_controls`, `get_obligation`, `get_essentials_action`, `diff_release`, `interrogate`.
- **Control tracking.** `track_plan`, `track_entry`, `track_gaps`, `track_impact`, `track_ci` return content for the agent to
  write; `ism-requirements-au verify` checks `.ism/controls.yaml` offline in CI.
- **SSP annex.** `ssp_annex_schema`, `draft_ssp_annex` (the five user-owned columns only) and `ssp_annex_xlsx_instructions`.
- Knowledge base compiled from ISM OSCAL v2026.09.4 (1,143 controls and 49 principles), 58 Essentials actions and the
  Essential Eight crosswalk. Strictly read-only; no network.
- Knowledge base rebuilt on 14 December 2026. The NIST source now names both publications it quotes (SP 800-161 Rev. 1
  Update 1 and SP 800-45 Version 2) in place of a partial list. No control, rule, quotation or other field changed.
- `PROVENANCE.md`: the knowledge base's sources, versions and licences, how its text is checked, and its known gaps.
- Docker image and MCP Registry entry; the image mounts the project at `/work`.

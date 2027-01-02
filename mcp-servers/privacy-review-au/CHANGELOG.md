# Changelog

## 0.3.0 (2027-01-02)

- **The Privacy Act text is now Compilation No. 106**, in force from 1 January 2027. Two provisions changed. APP 7.8 (direct
  marketing) now also gives way to s 62P(2) of the Interactive Gambling Act 2001, and s 33C lets the Commissioner assess how
  personal information is handled under Divisions 3 and 4 of Part 7C of that Act. No rule, heuristic or quotation changed.
- **A project can be sent instead of read from disk.** `review_project`, `interrogate`, `threshold_assessment` and
  `scan_repository` take `files`, a list of paths and contents, in place of `path`, for a server that can't see the project
  because it is hosted. The same files give the same findings either way. Nothing sent is written to disk or kept. A file named
  without its contents is an open question (`content-not-sent`).
- **`serve --http` is stateless.** Every request stands on its own, so a host can run several copies or restart one without
  breaking a conversation. Until now a client had to keep its session id and reach the same copy each time.
- **One request can't stop the server for everyone.** A file of a few kilobytes could be written so that a pattern took hours to
  match, and nobody else was answered meanwhile. Over HTTP, each review now runs in a process of its own, two at a time,
  and is stopped after 35 seconds. The answer then says nothing was reviewed. On MCP SDK 1.x, a review no longer makes other
  callers wait for it to finish.
- **Searching with the same word many times is fast.** A 30 KB query of one word repeated took about a second, and longer ones took longer. Results are the same.
- **Every tool has a title and says what it does to your data**, so a client can tell which tools only read. All 14 only
  read, and `probe_deployment` is marked as contacting an outside site.
- A shorter description in the registry listing.

## 0.2.2 (2026-12-31)

- **The Privacy Act text is now Compilation No. 105**, in force from 10 December 2026. APP 1.7–1.9 (automated decisions) are
  in the text of APP 1. `get_app` no longer returns them separately under `future`. The Act changes again on 1 January
  2027 (s 33C and APP 7, direct marketing), and that text is not included yet.
- The Telecommunications (Interception and Access) Act 1979 is now Compilation No. 135. The quotation from it is unchanged.
- Each source's note names the compilation its text comes from, taken from the Federal Register of Legislation's record.
- `data/manifest.json` is new: the data file's checksum, and the version and retrieval date of each source.
- No change to the rules' requirements, the scanner or how findings are ranked.

## 0.2.1 (2026-12-31)

- Published to PyPI as `privacy-review-au`, as well as the Docker image, so an MCP client can run it with `uvx` and no Docker.
- `server.json` description reworded to use the words people search for.
- **Links can't lead out of the allowed directories.** With `PRIVACY_REVIEW_AU_ROOTS` set, a symbolic link inside an allowed
  directory was followed wherever it pointed. One that leads outside is now skipped, and listed in
  `coverage.links_outside_allowed_directories` and in the open questions. With no directories set, links are followed as before.
- **A scan no longer runs a program the scanned directory names.** `git ls-files` obeyed `core.fsmonitor` in the project's
  own `.git/config`, so scanning a directory someone else prepared could run their code. A normal `git clone` doesn't
  carry that file.
- **`serve --http` starts again.** It crashed at startup on MCP SDK 2.x, which a fresh install now gets. On SDK 1.x it
  started, but with `HOST` set to anything other than loopback it answered 421 to clients using the real hostname.
- README and docs: install from PyPI with `uvx`, and say that APP 1.7–1.9 have commenced. The bundled Privacy Act text is
  unchanged.

## 0.2.0 (2026-12-14)

The server is now a privacy review first, and a threshold assessment second.

- **New main tool, `review_project`.** It reads code, documents and recorded observations, and returns
  findings at three levels (critical: resembles a final decision that went against the entity; high:
  reads as an APP contravention at face value; caution: not enough information). It also returns open
  questions with the evidence that would settle each, a coverage report, and threshold readiness. It
  needs no answers.
- **New tools:** `interrogate` and `list_observation_kinds`.
- **Documents are read.** Markdown, text and HTML passages that bear on privacy are flagged for reading.
  PDFs and Office files are listed as unread instead of being skipped silently.
- **Observations.** Facts recorded from any material, with their source, answer threshold questions
  and can match decided-case patterns.
- **Threshold assessment fixes.** SaaS SDKs found in code no longer recommend a PIA on their own, and
  no longer count twice (third party and overseas). Questions are no longer reported as "not
  detected" when no code was examined. A new answer, `indicated`, covers questions documents mention
  but nobody has confirmed.
- **Prompts** answer from the evidence first and ask the user only what is left, instead of working
  through every threshold question.
- New CLI commands `review` (with `--fail-on` for CI) and `kinds`. `threshold` accepts `--doc` and
  `--observations`.
- **Renamed** from `privacy-impact-threshold-au` to `privacy-review-au`. The package, module, command,
  environment variables (`PRIVACY_REVIEW_AU_ROOTS`, `PRIVACY_REVIEW_AU_LIVE`) and the ignore markers
  (`privacy-review: ignore`) all changed.
- Documentation reorganised into `docs/`, with `PROVENANCE.md` giving the knowledge base's sources,
  licences and checks. The working files that built it are no longer in this folder.
- **Docker image and MCP Registry entry.** The image mounts the project at `/work` and limits the server to
  it. `server.json` lists the image only; the package is not published to PyPI.
- `review_project` accepts `project_name`.

## 0.1.0

First version: a threshold assessment from a code scan and the team's answers to 17 questions.

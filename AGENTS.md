# civic-lab — guide for AI agents

civic-lab is DeepCivic's shelf of shareable tools: agent skills under `skills/` and
Model Context Protocol servers under `mcp-servers/`. Everything here is published for other
people to use, so every file must make sense to a stranger with nothing but this repository.

This file is always loaded. Longer rules live in [`agents/`](agents/README.md) and are read
on demand. There are deliberately no nested `AGENTS.md` files; a server's own README is its
user documentation, not a second agent guide.

## The one invariant

> **An AI may write a check. It may never decide whether a check passes.**

Every verdict a server returns (a finding, a level, a citation match, a spelling error, a
check digit) comes from ordinary code over bundled data. **Same input, same output: no
model, no clock, and no network unless the user asked for it.** No server here calls a
language model, and none may start. Detecting that *someone else's* code uses a model is
fine; calling one to adjudicate is not. See
[controls-never-adjudicate-with-llm](agents/rules/controls-never-adjudicate-with-llm.md).

Writing a new detector is ordinary work. **Changing an existing one is a claim about what it
catches**, so show its tests pass in both directions before and after
([testing-assert-both-directions](agents/rules/testing-assert-both-directions.md)).

## Layout

| Path | What it is |
| :--- | :--- |
| `skills/<name>/SKILL.md` | One agent skill per directory |
| `mcp-servers/<name>/` | One independent Python package per server: its own `pyproject.toml`, tests, README, NOTICE, and usually a Dockerfile and `server.json` |
| `.github/workflows/mcp-servers.yml` | CI. Discovers every `mcp-servers/*/pyproject.toml`; tests on Linux, macOS and Windows; launches each server over stdio |
| `.github/workflows/mcp-release.yml` | Release on a `<package>-v<version>` tag |
| `.github/workflows/data-pr.yml` | Runs on every pull request: each snapshot matches its `manifest.json`, and a data-bot pull request changes only `mcp-servers/*/src/*/data/*.json` and that server's `NOTICE` attribution lines ([`data_pr_check.py`](.github/scripts/data_pr_check.py)) |
| `.github/CODEOWNERS` | Asks for the maintainer's review of data paths and `.github/` |
| `.github/scripts/mcp_smoke.py` | Starts a server as a client would and lists its tools |
| `agents/` | Rules for agents working here |

## Running a server's checks

From `mcp-servers/<name>/`, the same steps CI runs:

```bash
uv venv --python 3.15
uv pip install -e ".[dev]"
uv run --no-sync python -m pytest -q
uv run --no-sync python ../../.github/scripts/mcp_smoke.py
```

Use `uv venv`, not `python -m venv`. Tests use synthetic or bundled data and need no
network. There is no repository-wide `make`, lint or test target; don't report one as run.

## While you work

**Always**

- Keep each server offline-first. Its core tools work with no network. A network feature is
  opt-in and says plainly when it did not run
  ([reporting-not-run-is-not-clean](agents/rules/reporting-not-run-is-not-clean.md)).
- Keep each package self-contained. A server must not import from another server or from
  anything outside its own directory.
- Update the server's README, and its CHANGELOG where it has one, in the same change as
  the behaviour.
- Record where bundled or derived third-party content came from, and its licence, in that
  server's `NOTICE` ([provenance-record-upstream](agents/rules/provenance-record-upstream.md)).
- Prefer "I could not verify this" to a confident guess
  ([quality-claims-need-receipts](agents/rules/quality-claims-need-receipts.md)).
- Write comments that explain **why**, not what.

**Ask first**

- Adding a runtime dependency to any package.
- Changing what an existing detector, rule or scoring step flags.
- Editing anything under `.github/`.
- Pushing a release tag. A tag publishes the PyPI package, the Docker image and the MCP Registry entry.
- Changing which packages publish to PyPI. It is opt-in per package, through `server.json`, and all six opt in. A
  published version can never be replaced or reused.
- Adding a new top-level directory, or a new server or skill.
- Deleting anything you were not asked to delete.

**Never**

- Put a model in the decision path of a verdict.
- Weaken a test or CI check to make it pass. Fix the cause, or leave it red and say why
  ([ci-never-weaken-a-gate](agents/rules/ci-never-weaken-a-gate.md)).
- Report something that did not run as clean.
- Commit secrets, `.env` files, API keys or GUIDs, or downloaded datasets.
- Reference private repositories, local machine paths or internal tooling. This repository
  is public.

## Don't touch

Generated files and third-party text. Editing either produces a file that looks
authoritative and is not, and in the third-party case one whose licence no longer
describes it.

| Path | Why | Instead |
| :--- | :--- | :--- |
| `mcp-servers/*/src/*/data/kb.json` | Generated knowledge bases. Quotations are verbatim source text with hashes and offsets | Never hand-edit. A change arrives as a whole regenerated file in its own change, with `NOTICE` and `CHANGELOG` updated |
| `mcp-servers/sanctions-au/src/sanctions_au/data/dfat.json` | Generated from DFAT's published workbook (CC BY 4.0); its hashes are checked on load, so an edit makes it refuse to load | `tools/build_dfat_bundle.py` |
| `mcp-servers/writing-au/src/writing_au/data/phrases.json` | Generated from Harper (Apache-2.0); records the Harper commit | `tools/generate_phrase_data.py` |
| `mcp-servers/writing-au/src/writing_au/data/nltk_data/` | Third-party data: NLTK's packaging of the CMU Pronouncing Dictionary (BSD-style) | Nothing |
| `mcp-servers/writing-au/src/writing_au/dictionaries/` | Third-party dictionary data | Nothing |
| `mcp-servers/*/NOTICE`, `mcp-servers/*/LICENSE`, `LICENSE`, `agents/LICENSE-UPSTREAM` | Licence and attribution records | Change only when the licensing actually changes |
| `mcp-servers/*/tests/fixtures/bad/` | Deliberately bad inputs that detectors must catch | Add a fixture; never "fix" one |
| `mcp-servers/abr-au/.data/` | A user's downloaded ABR extract and the index built from it. Git-ignored | Nothing. Never commit it |

## Rules

The full index is [`agents/README.md`](agents/README.md). Read a rule when its subject
comes up rather than loading them all.

# Changelog

## 0.1.1 (2027-01-01)

- **Correct Australian words are no longer called American.** `check`, `draft` and `curb` are never flagged. `license`,
  `practice`, `meter` and `tire` are flagged only where the words before them show the American use: "a license" is
  flagged, "to license" is not. `prize` is no longer "corrected" to `prise`, and `Labor` and `Gray` with a capital are
  taken as names. The cost is that some American uses now go unflagged, such as "a bank check" or "a draft of air".
- **`a`/`an` is right for more words.** "A unanimous vote", "an MOU", "an FOI request", "an SES officer" and similar were
  flagged, and the wrong forms were not. `FAQ` takes either.
- **Addresses, file names and abbreviations are not punctuation errors.** `www.abs.gov.au`, email addresses, `file.txt`,
  `section 4.a`, `e.g.` and `9 a.m.` no longer ask for a space or a capital letter.
- **The reading level never uses the network.** On first use textstat didn't recognise the bundled dictionary, and
  downloaded another copy into `~/nltk_data`. That copy, or any other one on NLTK's search path, was then used in place
  of the bundled one, so a result could depend on the machine. Only the bundled dictionary is used now.
- **HTTP mode answers under a real hostname.** Bound to anything other than loopback, including the default `0.0.0.0`,
  it answered 421 to any client whose Host header was not localhost. With `HOST=127.0.0.1` that check stays on.
- **147 more phrase corrections**, taking `check_grammar` from 424 to 571, such as "bain of my existence", "hi-jacked" and
  "the worse thing". None is removed or changed. They come from Harper at commit
  `9ddf6b5b6d3306399bec26c6e2e4beedb6563998`, which `phrases.json` now records, and `data/manifest.json` is new.
- Published to PyPI as `writing-au`, as well as the Docker image, so an MCP client can run it with `uvx` and no Docker.
- `server.json` description reworded to use the words people search for. No change to what the server does.

## 0.1.0 (2026-12-17)

First release.

- Three deterministic, offline checks: `check_spelling` (the en_AU Hunspell dictionary, with Americanisms labelled),
  `check_grammar` (424 phrase corrections and `a`/`an` detection from Harper, plus mechanical rules) and
  `get_reading_level` (Flesch-Kincaid grade mapped to an Australian school year).
- Everything the checks read ships in the package, including the CMU Pronouncing Dictionary that textstat would
  otherwise download on first use, so the server runs air-gapped.
- Docker image `ghcr.io/deepcivic/writing-au` for linux/amd64 and linux/arm64, stdio by default. `--http` or
  `MCP_TRANSPORT=http` serves stateless streamable-HTTP on `/mcp`; build with `--build-arg MCP_TRANSPORT=http` for a
  host such as AWS Bedrock AgentCore Runtime that cannot pass either.

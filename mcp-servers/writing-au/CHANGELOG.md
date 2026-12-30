# Changelog

## Unreleased

- **The reading level never uses the network.** On first use textstat didn't recognise the bundled dictionary, and
  downloaded another copy into `~/nltk_data`. That copy, or any other one on NLTK's search path, was then used in place
  of the bundled one, so a result could depend on the machine. Only the bundled dictionary is used now.

- **HTTP mode answers under a real hostname.** Bound to anything other than loopback, including the default `0.0.0.0`,
  it answered 421 to any client whose Host header was not localhost. With `HOST=127.0.0.1` that check stays on.

## 0.1.1 (2026-12-29)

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

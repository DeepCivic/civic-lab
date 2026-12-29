# Changelog

## 0.1.1 (unreleased)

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

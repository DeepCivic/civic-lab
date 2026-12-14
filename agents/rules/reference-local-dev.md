---
title: Local development setup
impact: LOW
tags: reference, setup
---

## Local development setup

**Impact: LOW**

Each server is its own package with its own environment. Work from its directory:

```bash
cd mcp-servers/<name>
uv venv --python 3.15
uv pip install -e ".[dev]"
uv run --no-sync python -m pytest -q
uv run --no-sync python ../../.github/scripts/mcp_smoke.py   # starts it and lists tools
uv build                                                     # sdist and wheel, as CI does
```

CI supports one Python: the current stable release, set in
`.github/workflows/mcp-servers.yml`. Use `uv venv` rather than `python -m venv`.

Tests need no network and no downloaded data. They use synthetic inputs or the bundled
knowledge base. A test that needs the network is a test that fails on an air-gapped
machine, and these servers must work there.

To build a server's image locally:

```bash
docker build -t <name> mcp-servers/<name>
```

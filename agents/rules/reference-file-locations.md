---
title: Key file locations
impact: LOW
tags: reference
---

## Key file locations

**Impact: LOW**

| What | Where |
| :--- | :--- |
| Agent guide (always loaded) | `AGENTS.md`, imported by `CLAUDE.md` |
| Agent rules | `agents/rules/` |
| Skills | `skills/<name>/SKILL.md` |
| A server's package | `mcp-servers/<name>/` |
| A server's code | `mcp-servers/<name>/src/<name_with_underscores>/` |
| A server's bundled knowledge base (generated) | `mcp-servers/<name>/src/<pkg>/data/kb.json` |
| A server's scan detectors | `mcp-servers/<name>/src/<pkg>/scan/detectors.py` |
| A server's tests and fixtures | `mcp-servers/<name>/tests/` |
| Third-party attribution | `mcp-servers/<name>/NOTICE` |
| MCP Registry metadata | `mcp-servers/<name>/server.json` |
| CI (tests, smoke test, build) | `.github/workflows/mcp-servers.yml` |
| Release on tag | `.github/workflows/mcp-release.yml` |
| Stdio smoke test | `.github/scripts/mcp_smoke.py` |

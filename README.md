# civic-lab

A collection of tools, skills, and utilities used in DeepCivic development.

This repository is a monorepo that grows over time. It currently holds two
kinds of artifact:

## `skills/`

Reusable [agent skills](https://agentskills.io), one directory per
skill with a `SKILL.md` definition, for drafting and reviewing work in
Australian Government and go-to-market contexts:

| Skill | Purpose |
| --- | --- |
| [ai-model-best-application](skills/ai-model-best-application/SKILL.md) | Work out the single most valuable use for an AI model, from what it can do and what the market needs. |
| [au-gov-email-letter](skills/au-gov-email-letter/SKILL.md) | Draft or review emails/letters in Australian Government style. |
| [au-gov-formal-writing](skills/au-gov-formal-writing/SKILL.md) | Draft or review formal Australian Government content using formal tone, per the Style Manual. |
| [au-gov-report](skills/au-gov-report/SKILL.md) | Draft or review internal reports in Australian Government style. |
| [elevator-pitch](skills/elevator-pitch/SKILL.md) | Turn a business case, notes or a one-line idea into a spoken-style investor pitch of 200 words or fewer, with each claim's evidence status. |
| [gtm-adoption-assumptions](skills/gtm-adoption-assumptions/SKILL.md) | Develop go-to-market and adoption assumptions for a product or service. |
| [maturity-model-architect](skills/maturity-model-architect/SKILL.md) | Collaboratively build a capability maturity model from one or more datasets. |
| [oss-assessment](skills/oss-assessment/SKILL.md) | Evidence-first assessment of an OSS repository against the DPG Standard and OpenSSF guide, with emphasis on architecture and code. |
| [oss-solution-architect](skills/oss-solution-architect/SKILL.md) | Turn requirements into an annotated OSS-based architecture with open decisions and a backlog. |
| [product-feature-interpreter](skills/product-feature-interpreter/SKILL.md) | Analyse an enterprise software product for a buyer: what is standard, what is new, and what it means. |

To install them, run this and choose the ones you want:

```bash
npx skills add DeepCivic/civic-lab
```

It uses the open [skills](https://github.com/vercel-labs/skills) installer, which works with Claude Code and other
agents, and sends anonymous usage data unless you set `DISABLE_TELEMETRY=1`. You can also copy a skill's directory
into your agent's skills folder.

## `mcp-servers/`

[Model Context Protocol](https://modelcontextprotocol.io) servers.

| Server | Purpose |
| --- | --- |
| [abr-au](mcp-servers/abr-au/) | Australian Business Register (ABN Lookup) data: offline ABN/ACN validation, a local bulk-extract index, and optional live ABR web services. |
| [ism-requirements-au](mcp-servers/ism-requirements-au/) | Derive and track the Australian Government ISM, Essentials and PSPF requirements for a system: which obligations and controls apply, what in a repository would stop authorisation, and deterministic control tracking with an SSP annex export. Verified quotations; offline and read-only. |
| [privacy-review-au](mcp-servers/privacy-review-au/) | Privacy review under the Australian Privacy Principles: reads code and documents, ranks findings by decided-case precedent, face-value APP contraventions and cautions, lists the open questions with the evidence that would settle them, and drafts the threshold assessment. Verified citations. |
| [procurement-grants-au](mcp-servers/procurement-grants-au/) | How the Australian Government buys things and gives grants, for people outside government: the CPRs, the CGRPs, the PGPA Act and Rule, the GPJR Act and Finance guidance as verbatim passages with labels, reviewed question-and-answer pairs, and thresholds and time limits worked out. Offline and read-only; not legal advice. |
| [sanctions-au](mcp-servers/sanctions-au/) | Screen people, organisations, vessels and sponsors against the DFAT Consolidated List and the ABF Register of Sanctioned Sponsors, from local versioned snapshots. Potential matches with reasons, conflicts and confidence; offline screening, batch support. Plus optional GLEIF LEI lookups (off by default). |
| [writing-au](mcp-servers/writing-au/) | Deterministic Australian English writing checks: spelling, grammar, and reading level. |

Each server is also listed on [MCPrush](https://mcprush.com/deepcivic):

[![ABN Lookup (unofficial client) MCP server](https://mcprush.com/badge/abn-lookup-unofficial-client-mcp/card.svg)](https://mcprush.com/to/abn-lookup-unofficial-client-mcp?ref=badge)
[![Australian ISM requirements and authorisation readiness MCP server](https://mcprush.com/badge/australian-ism-requirements-and-authorisation-mcp/card.svg)](https://mcprush.com/to/australian-ism-requirements-and-authorisation-mcp?ref=badge)
[![Australian privacy review (APPs) MCP server](https://mcprush.com/badge/australian-privacy-review-apps-mcp/card.svg)](https://mcprush.com/to/australian-privacy-review-apps-mcp?ref=badge)
[![Australian Government procurement and grants rules MCP server](https://mcprush.com/badge/australian-government-procurement-and-grants-mcp/card.svg)](https://mcprush.com/to/australian-government-procurement-and-grants-mcp?ref=badge)
[![Australian sanctions screening (unofficial) MCP server](https://mcprush.com/badge/australian-sanctions-screening-unofficial-mcp/card.svg)](https://mcprush.com/to/australian-sanctions-screening-unofficial-mcp?ref=badge)
[![Australian English writing checks MCP server](https://mcprush.com/badge/australian-english-writing-checks-mcp/card.svg)](https://mcprush.com/to/australian-english-writing-checks-mcp?ref=badge)

Each server is an independent Python package (its own `pyproject.toml`),
released on its own, in the same way as
[modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers):

- **CI** ([mcp-servers.yml](.github/workflows/mcp-servers.yml)) discovers
  every `mcp-servers/*/pyproject.toml`. It tests each package on Linux, macOS
  and Windows, on the current stable Python, the only version supported. It
  also launches each server over stdio and lists its tools.
- **Releases** ([mcp-release.yml](.github/workflows/mcp-release.yml)) run
  when you push a `<package>-v<version>` tag. A package with a `Dockerfile`
  publishes its image to ghcr.io, and one with a `server.json` publishes to
  the MCP Registry. PyPI is opt-in: only a package whose `server.json` lists
  a PyPI package is published there. All six servers do, from their first
  release after 17 December 2026. The steps before a tag are in
  [CONTRIBUTING.md](CONTRIBUTING.md#releasing-a-server).

## Repository layout

```
civic-lab/
├── AGENTS.md                       # Guide for AI agents working here (CLAUDE.md imports it)
├── agents/rules/                   # Engineering rules agents read on demand
├── .github/                        # CI + per-package release workflows
├── skills/                         # One directory per skill, each with a SKILL.md
│   ├── ai-model-best-application/
│   │   └── SKILL.md
│   ├── au-gov-email-letter/
│   │   └── SKILL.md
│   ├── au-gov-formal-writing/
│   │   └── SKILL.md
│   ├── au-gov-report/
│   │   └── SKILL.md
│   ├── elevator-pitch/
│   │   └── SKILL.md
│   ├── gtm-adoption-assumptions/
│   │   └── SKILL.md
│   ├── maturity-model-architect/
│   │   └── SKILL.md
│   ├── oss-assessment/
│   │   └── SKILL.md
│   ├── oss-solution-architect/
│   │   └── SKILL.md
│   └── product-feature-interpreter/
│       └── SKILL.md
└── mcp-servers/
    ├── abr-au/                     # MCP server: ABN Lookup / ABR data
    ├── ism-requirements-au/        # MCP server: ISM requirements, authorisation readiness, control tracking
    ├── privacy-review-au/          # MCP server: privacy review and threshold assessment (APPs)
    ├── procurement-grants-au/      # MCP server: Commonwealth procurement and grants rules, verbatim
    ├── sanctions-au/               # MCP server: DFAT and ABF sanctions screening
    └── writing-au/                 # MCP server: AU English writing checks
```

## Licence

This repository is licensed under the [Apache License 2.0](LICENSE).

Individual subprojects may bundle third-party data or ported code under their
own terms; these are attributed in-place (for example,
[mcp-servers/writing-au/NOTICE](mcp-servers/writing-au/NOTICE) and the
bundled dictionary's licence). See each subproject's `README` for details.
`abr-au` bundles no register data; it reads the ABN Bulk Extract you download
(CC BY 3.0 AU), see [mcp-servers/abr-au/NOTICE](mcp-servers/abr-au/NOTICE).

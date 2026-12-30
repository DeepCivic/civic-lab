# Australian Writing MCP

An [MCP](https://modelcontextprotocol.io) server that gives any LLM client
(Claude, ChatGPT, Copilot, local models) three **deterministic** content-quality
checks for Australian English writing:

| Tool | Purpose |
| --- | --- |
| `check_spelling` | Enforce Australian English spelling (color → colour, organize → organise) and flag genuine misspellings. |
| `check_grammar` | Rule-based grammar, punctuation and usage checks. |
| `get_reading_level` | Reading age / grade level mapped to the Australian school year. |

All checks are deterministic and run fully offline — the same input always
produces the same output, with no network calls or LLM inference. Everything
they read ships in the package: the en_AU dictionary, the phrase corrections
(`src/writing_au/data/phrases.json`) and the CMU Pronouncing Dictionary that the
reading level counts syllables with (`src/writing_au/data/nltk_data/`, which
textstat would otherwise download on first use).

[![Australian English writing checks MCP server](https://mcprush.com/badge/australian-english-writing-checks-mcp/card.svg)](https://mcprush.com/to/australian-english-writing-checks-mcp?ref=badge)

## How it works

- **Spelling** — the bundled [en_AU Hunspell dictionary](https://github.com/DeepCivic/civic-lab/tree/main/mcp-servers/writing-au/src/writing_au/dictionaries/en_AU)
  (~50k entries) is the source of truth, read with the pure-Python
  [`spylls`](https://github.com/zverok/spylls) engine. American spellings are
  labelled `americanism` (via a curated map + `-ize`/`-yze` suffix rules, each
  verified against the dictionary); other unknown words are labelled
  `misspelling`. Both come with suggestions. Words that are correct in Australia
  for one meaning (`license`, `practice`, `meter`, `tire`) are flagged only where
  the words before them show the American use; `check`, `draft` and `curb` never are.
- **Grammar** — three layers: (1) 400+ curated phrase corrections (idioms,
  eggcorns, usage errors) and (2) dialect-aware `a`/`an` detection, both ported
  from [Harper](https://github.com/Automattic/harper) (Apache-2.0; see
  [NOTICE](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/writing-au/NOTICE)), plus (3) high-precision mechanical rules for repeated words,
  spacing, punctuation, capitalisation and `could of` → `could have`. It is
  rule/data-driven, not a statistical parser.
- **Reading level** — [`textstat`](https://github.com/textstat/textstat)
  computes the Flesch-Kincaid grade, which is mapped to an Australian year level
  (Foundation → Year 12 → Tertiary) and an approximate reading age. Syllables are
  counted with the bundled CMU Pronouncing Dictionary (see [NOTICE](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/writing-au/NOTICE)).

## Install

```bash
cd mcp-servers/writing-au
uv venv && source .venv/bin/activate
uv pip install -e .
```

(Or `pip install -e .`.)

## Run

```bash
python -m writing_au.server          # stdio (local client spawns it)
python -m writing_au.server --http   # streamable-HTTP on 0.0.0.0:8000/mcp
```

The `--http` mode (also enabled by `MCP_TRANSPORT=http`) serves stateless
streamable-HTTP and honours `HOST`/`PORT`. It's the form managed MCP hosts
require — see [deploy/aws](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/writing-au/deploy/aws/README.md) for AWS Bedrock AgentCore
Runtime.

### Docker

Each release publishes `ghcr.io/deepcivic/writing-au:<version>` for
linux/amd64 and linux/arm64. It needs no network and no volume.

```bash
docker run -i --rm ghcr.io/deepcivic/writing-au:0.1.0                 # stdio
docker run --rm -p 8000:8000 ghcr.io/deepcivic/writing-au:0.1.0 --http  # HTTP on /mcp
```

For a host that starts the image without arguments or environment, build it
with HTTP as the default: `--build-arg MCP_TRANSPORT=http`.

### Register with Claude Code / Claude Desktop

```json
{
  "mcpServers": {
    "writing-au": {
      "command": "python",
      "args": ["-m", "writing_au.server"],
      "cwd": "/path/to/civic-lab/mcp-servers/writing-au",
      "env": { "PYTHONPATH": "src" }
    }
  }
}
```

## Example output

`check_spelling("The color of our neighbourhood.")`

```json
{
  "ok": false,
  "issue_count": 1,
  "issues": [
    {
      "word": "color",
      "offset": 4,
      "category": "americanism",
      "suggestions": ["colour"],
      "message": "American spelling; use Australian 'colour'."
    }
  ]
}
```

`get_reading_level("The cat sat on the mat. We had fun.")`

```json
{
  "australian_year_level": "Foundation (Prep/Kindergarten)",
  "reading_age_years": 5,
  "flesch_kincaid_grade": -1.4,
  "flesch_reading_ease": 116.1,
  "metrics": { "sentences": 2, "words": 9, "syllables": 9 }
}
```

## Tests

```bash
pip install -e ".[dev]"
pytest
```

## Licensing

This MCP server is part of [civic-lab](https://github.com/DeepCivic/civic-lab) and is licensed under the
[Apache License 2.0](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/writing-au/LICENSE). It bundles and ports third-party work under permissive
terms — see [NOTICE](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/writing-au/NOTICE) for the Harper attribution. The bundled en_AU
dictionary is distributed under its original SCOWL-derived permissive terms;
see [LICENSE](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/writing-au/src/writing_au/dictionaries/en_AU/LICENSE).

<!-- The MCP Registry reads this line on PyPI to check who owns the package. mcp-name: io.github.DeepCivic/writing-au -->

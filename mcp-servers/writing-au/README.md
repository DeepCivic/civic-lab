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
they read ships in the package: the en_AU dictionaries, the phrase corrections
(`src/writing_au/data/phrases.json`) and the CMU Pronouncing Dictionary that the
reading level counts syllables with (`src/writing_au/data/nltk_data/`, which
textstat would otherwise download on first use).

[![Australian English writing checks MCP server](https://mcprush.com/badge/australian-english-writing-checks-mcp/card.svg)](https://mcprush.com/to/australian-english-writing-checks-mcp?ref=badge)

## How it works

- **Spelling** — a word is right if either of two bundled releases of the
  [en_AU Hunspell dictionary](https://github.com/DeepCivic/civic-lab/tree/main/mcp-servers/writing-au/src/writing_au/dictionaries)
  has it (2020 and 2026, ~50k entries each), read with the pure-Python
  [`spylls`](https://github.com/zverok/spylls) engine, or if it is in a short
  [list of Australian words and names](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/writing-au/src/writing_au/australian_words.txt)
  they lack, such as `wellbeing` and `Centrelink`. American spellings are
  labelled `americanism` (via a curated map + `-ize`/`-yze` suffix rules, each
  verified against the dictionary); other unknown words are labelled
  `misspelling`. Both come with suggestions. Words that are correct in Australia
  for one meaning (`license`, `practice`, `meter`, `tire`) are flagged only where
  the words before them show the American use; `check`, `draft` and `curb` never are.
  Skipped by their shape: abbreviations of two to six capitals (`GST`, `SMEs`),
  names with a capital inside (`AusTender`), web and email addresses, and file names.
  So a short misspelling in capitals, such as `TEH`, is caught only in a line that is
  all capitals. Names of people and less common places are still flagged.
- **Grammar** — three layers: (1) 500+ curated phrase corrections (idioms,
  eggcorns, usage errors) and (2) dialect-aware `a`/`an` detection, both ported
  from [Harper](https://github.com/Automattic/harper) (Apache-2.0; see
  [NOTICE](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/writing-au/NOTICE)) with a few common phrases it lacks, plus (3) high-precision mechanical rules for repeated words,
  spacing, punctuation, capitalisation and `could of` → `could have`. It is
  rule/data-driven, not a statistical parser.
- **Reading level** — [`textstat`](https://github.com/textstat/textstat)
  computes the Flesch-Kincaid grade, which is mapped to an Australian year level
  (Foundation → Year 12 → Tertiary) and an approximate reading age. Syllables are
  counted with the bundled CMU Pronouncing Dictionary (see [NOTICE](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/writing-au/NOTICE)).

[How writing-au is maintained](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/writing-au/docs/how-it-is-maintained.md) says where the content comes from, who decides each step, and where AI is used.

## Install

With [uv](https://docs.astral.sh/uv/) installed, add the server to your MCP client. `uvx` fetches it from
PyPI and runs it, with no separate install step.

**Claude Desktop / Claude Code** (`mcpServers`):

```json
{
  "mcpServers": {
    "writing-au": {
      "command": "uvx",
      "args": ["writing-au"]
    }
  }
}
```

Or use the [Docker image](#docker). The first run downloads the package; after that the checks need no network.

## Run

```bash
uvx writing-au          # stdio (what MCP clients launch)
uvx writing-au --http   # streamable-HTTP on 0.0.0.0:8000/mcp
```

The `--http` mode (also enabled by `MCP_TRANSPORT=http`) serves stateless
streamable-HTTP and honours `HOST`/`PORT`. It's the form managed MCP hosts
require — see [deploy/aws](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/writing-au/deploy/aws/README.md) for AWS Bedrock AgentCore
Runtime.

Over HTTP only, so that one request can't hold up the others, a text can have up to 50,000 characters, only the first 50 different
misspelled words get suggestions, and only the first 1,000 issues are listed. `issue_count` still counts every issue, and a `note`
says when a limit was reached.

### Docker

Each release publishes `ghcr.io/deepcivic/writing-au:<version>` for
linux/amd64 and linux/arm64. It needs no network and no volume.

```bash
docker run -i --rm ghcr.io/deepcivic/writing-au:0.1.3                 # stdio
docker run --rm -p 8000:8000 ghcr.io/deepcivic/writing-au:0.1.3 --http  # HTTP on /mcp
```

For a host that starts the image without arguments or environment, build it
with HTTP as the default: `--build-arg MCP_TRANSPORT=http`.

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
  "flesch_kincaid_grade": -2.0,
  "flesch_reading_ease": 117.7,
  "metrics": { "sentences": 2, "words": 9, "syllables": 9 },
  "note": "Flesch-Kincaid grade is a US grade level; Australian year levels align approximately 1:1. Reading age is grade + 5 years."
}
```

## Tests

```bash
cd mcp-servers/writing-au
uv venv && uv pip install -e ".[dev]"
uv run --no-sync python -m pytest -q
```

## Licensing

This MCP server is part of [civic-lab](https://github.com/DeepCivic/civic-lab) and is licensed under the
[Apache License 2.0](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/writing-au/LICENSE). It bundles and ports third-party work under permissive
terms — see [NOTICE](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/writing-au/NOTICE) for the Harper attribution. The bundled en_AU
dictionaries are distributed under their original SCOWL-derived permissive terms;
see the LICENSE beside [each of them](https://github.com/DeepCivic/civic-lab/tree/main/mcp-servers/writing-au/src/writing_au/dictionaries).

<!-- The MCP Registry reads this line on PyPI to check who owns the package. mcp-name: io.github.DeepCivic/writing-au -->

# Sanctions MCP (Australia)

An [MCP](https://modelcontextprotocol.io) server that screens people, organisations, vessels and
sponsors against two Australian sources, from **locally held, versioned snapshots** (a DFAT snapshot ships with the
package), and (optionally) looks up Legal Entity Identifiers at GLEIF:

- the **DFAT Consolidated List** (sanctions designations), and
- the **ABF Register of Sanctioned Sponsors** (sponsors sanctioned for breaching their obligations).

> **Unofficial, and not legal advice.** sanctions-au is an independent tool, not affiliated with or
> endorsed by DFAT, the ABF or the Commonwealth. It returns *potential matches* with reasons. It never
> says a subject is or is not sanctioned, and "no match" does not clear anyone. See [Terms of use](#terms-of-use).

| Tool | Purpose |
| --- | --- |
| `screen_subject` | Screen one subject against DFAT, the ABF, or both. Name, aliases, date of birth, country, address, passport or other identifier, IMO, ABN/ACN, ABF date range. |
| `screen_batch` | Up to 100 subjects in one call, for onboarding, supplier review and rescreening. |
| `get_record` | The full stored record behind a match, including every DFAT alias. |
| `dataset_status` | Installed dataset versions, age, staleness, record counts and source hashes. |
| *12 GLEIF tools* | Optional LEI lookups, off by default. See [GLEIF lookups](#gleif-lookups-optional). |

**Optional GLEIF tools (off by default):** `lei_lookup`, `validate_lei`, `batch_lei_lookup`, `search_entity`,
`search_by_bic`, `search_by_isin`, `search_by_country`, `get_relationships`, `autocomplete`, `get_lei_issuer`,
`list_lei_issuers`, `get_reporting_exceptions`. See [GLEIF lookups](#gleif-lookups-optional).

[![Australian sanctions screening (unofficial) MCP server](https://mcprush.com/badge/australian-sanctions-screening-unofficial-mcp/card.svg)](https://mcprush.com/to/australian-sanctions-screening-unofficial-mcp?ref=badge)

## Configuration

All by environment variable, in the same style as the sibling servers (a flag is on for `1`, `true`, `yes` or `on`).

| Variable | Default | Effect |
| --- | --- | --- |
| `SANCTIONS_ENABLE_SCREENING` | on | The four screening tools. Never uses the network. |
| `SANCTIONS_ENABLE_GLEIF` | **off** | The twelve GLEIF tools. They send queries to `api.gleif.org`. |
| `SANCTIONS_DATA_DIR` | `~/.local/share/sanctions-au` (`%LOCALAPPDATA%\sanctions-au` on Windows) | Where the snapshots live. |
| `SANCTIONS_DFAT_MAX_AGE_DAYS`, `SANCTIONS_ABF_MAX_AGE_DAYS` | 7, 35 | Days before a staleness warning. |
| `MCP_TRANSPORT`, `HOST`, `PORT` | stdio, `127.0.0.1`, `8000` | Streamable HTTP, as `serve --http`. Over HTTP, one call can compare up to 200 names, counting aliases. |

A group that is switched off is **not offered to the client at all**, and the server instructions describe only what is on.
The two switches are independent: GLEIF alone, screening alone, or both. With both off the server starts, says so on
stderr, and offers no tools.

## Quick start

1. Install [uv](https://docs.astral.sh/uv/). `uvx` fetches the server from
   [PyPI](https://pypi.org/project/sanctions-au/) and runs it; there is no install step. DFAT screening works
   straight away, from the snapshot the package ships (see [The bundled DFAT snapshot](#the-bundled-dfat-snapshot)).
   For the ABF register, and for a DFAT list newer than the package's, fetch the data (this is the only step that
   uses the network):

   ```bash
   uvx sanctions-au refresh
   ```

2. Add the server to your MCP client (`mcpServers` in Claude Desktop / Claude Code):

   ```json
   { "mcpServers": { "sanctions": { "command": "uvx", "args": ["sanctions-au"] } } }
   ```

Screening makes **no network call**. Nothing about a subject leaves the machine, so it can run air-gapped:
refresh elsewhere, then copy the data directory (`SANCTIONS_DATA_DIR`) across.

## Refreshing the data

`sanctions-au refresh` fetches both sources, parses and checks them, and stores each as a new snapshot.
Run it on a schedule you control. `--source dfat|abf` does one. If a site refuses an automated download, save
the file in a browser and import it: `refresh --dfat-file FILE` (the `.xlsx`) or `--abf-file FILE` (the saved JSON response).

- **Versioned.** Each refresh that changes the data makes a new snapshot,
  `snapshots/<source>/<time>-<hash>-p<parser version>/`, and its id is the `dataset_version` quoted in every result.
- **Immutable and traceable.** A snapshot holds the source file exactly as received, the parsed records and a
  `meta.json` with the SHA-256 of both, read-only once written. Nothing edits it afterwards.
- **A bad refresh changes nothing.** A changed layout, an unrecognised row, an empty result, or a drop to under half the
  current record count (a likely broken download; `--force` overrides) fails the refresh and leaves the current dataset
  untouched. A damaged snapshot fails its hash check on load and is reported, never screened against.
- **Staleness is measured from the last confirmation**, not the last change, so an unchanged list is not "stale" just
  because nothing was published. Warnings appear after 7 days (DFAT) and 35 days (ABF); override with
  `SANCTIONS_DFAT_MAX_AGE_DAYS` and `SANCTIONS_ABF_MAX_AGE_DAYS`.

## The bundled DFAT snapshot

The package ships `src/sanctions_au/data/dfat.json`: the DFAT Consolidated List as published, parsed by the same
parser a refresh uses, with the same records hash and the same `dataset_version` a refresh of that workbook would
store. It records when the workbook was retrieved and the workbook's SHA-256. It is regenerated from DFAT's workbook
by `tools/build_dfat_bundle.py`, never edited by hand, and is checked against its own hashes when loaded: a damaged
copy is reported and never screened against.

- **Which copy is used.** Whichever was confirmed against DFAT more recently: a refresh newer than the package wins,
  and a package newer than your last refresh wins. On a tie, your refreshed copy. `dataset_status` says which
  (`origin`: `bundled` or `data_dir`), and every result quotes its `dataset_version`.
- **Staleness is the same rule.** The bundled copy's age is counted from its retrieval, so it is stale 7 days after
  the list was fetched for the release, not 7 days after you installed it. Refresh to clear the warning.
- **Only DFAT.** The ABF register is not bundled: refresh it yourself.
- Licensed CC BY 4.0 by DFAT; see [NOTICE](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/sanctions-au/NOTICE) for the attribution and what was changed.

[How sanctions-au is maintained](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/sanctions-au/docs/how-it-is-maintained.md) says where the content comes from, who decides each step, and where AI is used.

## How matching works

Deterministic and rule-based: the same input and datasets always give the same result. No model, no learned
weights, no probability. Every match says why it was returned.

| Name tier | Rule |
| --- | --- |
| exact | Same name ignoring case, accents and punctuation; or ignoring company-type words (Pty, Ltd, Inc, ...); or the same words in a different order |
| words | Every word of the shorter name appears in the longer one (at least two words) |
| similar | Similar spelling (at least 90% of characters agree); or every word of the shorter name appears in the longer one in this or another romanised spelling (at least two words) |
| one word | A search for a single word finds every listed name containing it ("Putin", "Wagner") |

The one-word rule runs one way: a longer name doesn't match a listing just because that listing has a one-word name.
A common word can match many records ("Ali" matches over a hundred on the DFAT list). A response shows the first 10, with
the full count in `total_matches` and `truncated: true`; add the rest of the name, a birth date or a country to narrow it.

**Names it can miss.** Two gaps give `no_match` for something that is listed, so search again before relying on one:

- **Some other spellings.** The romanised spellings compared are common ones, such as "Sergey" and "Sergei", "Yevgeniy"
  and "Evgeny", or "Khaled" and "Haled", in names of two words or more. Other spellings, words joined or split, and one
  word spelt differently can still be missed: "Gazprom Bank" doesn't find the listed "Gazprombank", and "Kadirov" alone
  doesn't find "Kadyrov", though "Ramzan Kadirov" does. Search the full name, the surname alone, and other spellings.
- **A vessel's former name.** DFAT gives these as a note ("Previous names include ..."), which is not compared with the
  name you search. Search by IMO number, which doesn't change.

**Confidence** is `high`, `medium` or `low`: a summary of how many independent checks agree, not a probability. A name
alone never reaches `high`. A matching identifier (IMO, passport number, ABN) does. Date-of-birth year, country and
address words each raise a name match one step. A contradiction (a birth year not among those listed for any of its
names, a different citizenship, a different ABN) lowers it one step and is listed in `conflicts`. What could not be
compared is listed in `notes`.

Each source returns one status: `potential_match`, `no_match`, `insufficient_information` (with what to add),
`not_applicable` (vessels are not on the ABF register) or `dataset_unavailable`. `overall` is `incomplete`, never
`no_match`, when any source could not be screened in full. In `screen_batch`, a subject with invalid input gets
`overall: invalid_input` and an `error`, and the other subjects are still screened.

A field that `screen_subject` or `screen_batch` doesn't recognise, such as `dob` for `date_of_birth`, is not used. It is
listed in `unrecognised_fields` and in `warnings`.

`not_used` lists the inputs that a source did not compare, either because it doesn't hold them or because they were too
short or the wrong length.

An abridged result:

```json
{ "overall": "potential_match",
  "dfat": { "status": "potential_match", "dataset_version": "dfat:20261114T102307Z-42e6b75747",
    "matches": [ { "confidence": "high", "confidence_basis": "agreeing on: country, date_of_birth, name; no conflicts found",
      "matched_on": [ { "field": "name", "method": "same name after ignoring case, accents and punctuation" } ],
      "conflicts": [], "record": { "id": "2", "name": "...", "type": "Individual" } } ] },
  "abf": { "status": "no_match", "dataset_version": "abf:..." },
  "warnings": ["The ABF updates its register monthly. A sponsor sanctioned recently may not appear yet."] }
```

## What the sources do and do not say

- **DFAT.** One listing has a primary name and any number of aliases and original-script names; aliases are screened too.
  Where DFAT gives an alias its own details, such as another birth date, they are kept on that alias and compared as
  well, and the result names the alias they came from.
  Date of birth is free text ("Approximately 1963", ranges, several dates), so **only the year is compared**. Passport
  and other identifiers are free text inside `additional_information`. An identifier of at least six characters
  matches only as a whole number, ignoring spaces and punctuation inside it (`FX 123-4567` matches `FX1234567`), never as
  part of a longer one. IMO numbers and ABNs are compared as digits only.
- **ABF.** The register updates **monthly**: a sponsor sanctioned recently may not appear yet. A trailing `*` on a
  sponsor name means an Administrative Review Tribunal review is pending; it is returned as `pending_review`. The register has no
  record id, so ids are hashes of the published row and change when the ABF edits it. ABN is a field; ACN is not,
  though the ABN field holds 9 digits (probably an ACN) on a few records, and an ACN match there is reported as unconfirmed.
- **Neither source is a complete picture of a person's or company's exposure.** Related parties, ownership and
  control are not in either dataset.

## GLEIF lookups (optional)

Twelve tools look up Legal Entity Identifiers at [GLEIF](https://www.gleif.org), rebuilt from
[olgasafonova/gleif-mcp-server](https://github.com/olgasafonova/gleif-mcp-server) with the same tool names and output keys.
**They are off, and not even offered to the client, unless `SANCTIONS_ENABLE_GLEIF=1`**, because, unlike screening, they send what you ask about to
`api.gleif.org`. Add `"env": { "SANCTIONS_ENABLE_GLEIF": "1" }` to your client config to turn them on.

An LEI says who an entity is, not whether it is sanctioned: use it to confirm identity, then screen the name. A
record with no parent is normal; `get_reporting_exceptions` returns why GLEIF says it has none. The rebuild fixes
several defects in the Go server (the reporting-exceptions URL and field names, the ISIN path, relationship fields,
8-character BICs). They are recorded, with what was checked and what was not, in
[docs/gleif-upstream-notes.md](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/sanctions-au/docs/gleif-upstream-notes.md).

## Docker

The image includes the DFAT snapshot, so DFAT screening needs no volume. Refreshed data (a newer DFAT list, and the
ABF register) lives in a volume. It defaults to a stdio server:

```bash
docker run --rm -v sanctions-data:/data ghcr.io/deepcivic/sanctions-au refresh
```

```json
{ "mcpServers": { "sanctions": { "command": "docker",
  "args": ["run", "-i", "--rm", "--network", "none", "-v", "sanctions-data:/data:ro", "ghcr.io/deepcivic/sanctions-au"] } } }
```

`--network none` is safe because screening never needs the network (leave `SANCTIONS_ENABLE_GLEIF` unset). `serve --http` serves streamable HTTP
(stateless, `/mcp`) on `HOST:PORT`, loopback by default. **It has no authentication of its own**: put it behind your
platform's authentication.

## Terms of use

Unofficial software, provided as is. Confirm any match against the current DFAT and ABF publications before acting.
The DFAT list is CC BY 4.0: keep the attribution in [NOTICE](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/sanctions-au/NOTICE) when you redistribute it. The ABF register is
CC BY 3.0 AU: attribute it to the Australian Government Department of Home Affairs. GLEIF data is CC0.

## Development

```bash
cd mcp-servers/sanctions-au
uv venv && uv pip install -e ".[dev]"
uv run pytest        # no network; synthetic, invented data, except tests/test_bundled_data.py, which checks the shipped dfat.json
```

<!-- The MCP Registry reads this line on PyPI to check who owns the package. mcp-name: io.github.DeepCivic/sanctions-au -->

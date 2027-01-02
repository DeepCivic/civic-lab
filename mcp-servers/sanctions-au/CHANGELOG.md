# Changelog

## 0.3.4 (2027-01-02)

- **The licences of the other two sources are now stated.** The ABF register is CC BY 3.0 AU and GLEIF's data is CC0. The
  README and `NOTICE` had said their terms were not checked.
- No change to screening or to the included DFAT list.

## 0.3.3 (2027-01-02)

- **An alias's own details are kept and compared.** DFAT gives some aliases a different birth date, place of birth,
  citizenship, address or passport number from the main name's. The server kept only the main name's, so a search for the
  alias with its own birth date could report a false conflict and a lower confidence. Each alias now keeps the details
  that differ, and a match names the alias they came from. On DFAT's list at 31 December 2026, 583 aliases have some.
  Every listing and name is unchanged.
- **Refresh once after updating** if you use your own refreshed copy of the list. A copy stored by an earlier version
  lacks these details until then.
- A dataset version now ends in the parser's version (`-p2`), because the same workbook now gives fuller records.
- [How sanctions-au is maintained](docs/how-it-is-maintained.md), for people deciding whether to rely on it.
- **Every tool has a title and says what it does to your data**, so a client can tell which tools only read. All of them only
  read, and the GLEIF tools are marked as contacting an outside service.
- **`serve --http` answers to a real hostname on MCP SDK 1.x.** With `HOST` set to anything other than loopback it started, but
  answered 421 to every client using that hostname. On SDK 2.x it already worked.
- **`serve --http` compares up to 200 names per call**, counting aliases. Each is compared with every listing, so one request with
  thousands of aliases kept the server busy for most of a minute. A call over the limit is refused whole, and says that nothing was
  screened. There is no limit over stdio.
- Shorter descriptions in the registry listing, for the server and two of its settings.

## 0.3.2 (2027-01-01)

- **Another romanised spelling is found when a middle name is missing.** "Sergey Lavrov" returned `no_match` although
  "Sergei Viktorovich LAVROV" is listed. Names are now also compared word by word, treating common romanised spellings
  as the same ("Sergey" and "Sergei", "Yevgeniy" and "Evgeny", "Khaled" and "Haled"). At least two words must agree,
  and the match is `low` confidence unless something else agrees. It applies to DFAT and the ABF register. This only
  adds matches: every match 0.3.1 returned is still returned.
- README: the spellings a search can still miss.

## 0.3.1 (2026-12-31)

- Published to PyPI as `sanctions-au`, as well as the Docker image, so an MCP client can run it with `uvx` and no Docker.
- `server.json` description reworded to use the words people search for.
- **The bundled DFAT list is the one published at 31 December 2026.** It still has 4,024 listings. DFAT amended 78 of them
  since the 0.3.0 copy, including one primary name.
- **Input that was not compared is now reported.** An identifier under six characters, an IMO number that isn't seven
  digits, a name or alias under three letters, and (on the ABF register) an ABN or ACN of the wrong length were skipped
  without a word. They are now listed in `not_used`.
- **A name too short to compare no longer gives `no_match`.** With an identifier that matched nothing, "Xi" returned
  `no_match` although the name was never compared. It now returns `insufficient_information`.
- **Unknown fields are reported.** `screen_subject` and `screen_batch` silently dropped a birth date sent as `dob`. It is
  now listed in the result's `unrecognised_fields`, and in `warnings`.
- **One-word names find longer listed names.** A search for "Putin" or "Wagner" returned `no_match`, because a match
  on words needed at least two. A one-word search now returns every listed name containing that word, on DFAT and the
  ABF register, at `low` confidence unless something else agrees. Searches for longer names are unchanged.
- README: install from PyPI with `uvx`, and the kinds of name a search can miss.

## 0.3.0 (2026-12-17)

- **Ships a DFAT Consolidated List snapshot** (`src/sanctions_au/data/dfat.json`, CC BY 4.0, attributed in
  [NOTICE](NOTICE)), so DFAT screening works straight after install, with no refresh. It holds exactly the records
  and hashes that `refresh --dfat-file` would store from the same workbook, and is checked against its own hashes
  when loaded. Screening uses whichever copy was confirmed against DFAT more recently, the bundled one or the data
  directory's; `dataset_status` names it (`origin`: `bundled` or `data_dir`). A refresh is refused if it would drop
  below half the records of the dataset in use, bundled or not. A damaged bundle is reported, and never screened
  against. `tools/build_dfat_bundle.py` regenerates it. The ABF register is not bundled.
- **DFAT refreshes work again.** DFAT's site refuses a user agent that contains a URL, and resets the connection
  for one that names github, so every download as `sanctions-au (+https://github.com/DeepCivic/civic-lab)` failed.
  The client now identifies itself as `sanctions-au/<version>`.
- Refreshed records are written as bytes, so a snapshot made on Windows hashes the same as one made elsewhere.

## 0.2.1 (2026-12-14)

- `server.json` description shortened to the MCP Registry's 100-character limit, which rejected 0.2.0. No change to
  the server or its knowledge base.

## 0.2.0

Adds twelve GLEIF LEI tools, rebuilt in Python from olgasafonova/gleif-mcp-server: `lei_lookup`,
`validate_lei`, `batch_lei_lookup`, `search_entity`, `search_by_bic`, `search_by_isin`, `search_by_country`,
`get_relationships`, `autocomplete`, `get_lei_issuer`, `list_lei_issuers`, `get_reporting_exceptions`. Off, and not offered to the
client, unless `SANCTIONS_ENABLE_GLEIF=1`, because they send queries to api.gleif.org. Screening can likewise be
switched off with `SANCTIONS_ENABLE_SCREENING=0`; each group is independent. Fixes the upstream defects recorded in
[docs/gleif-upstream-notes.md](docs/gleif-upstream-notes.md): the reporting-exceptions URL and field names, the
ISIN path, relationship field names, and 8-character BIC lookups.

Screening and data-capture fixes: refreshing an unchanged source now repairs a damaged current snapshot
instead of reconfirming it; an identifier matches only as a whole number, never as part of a longer one;
IMO numbers and ABNs are compared as digits only; a date of birth typed as a date in the DFAT workbook
keeps its year; an unreadable workbook cell fails the refresh with a report instead of a traceback; one
invalid subject in `screen_batch` is reported as `invalid_input` without failing the batch; and each
response reads the datasets once, so its results and `dataset_versions` always agree. GLEIF:
`list_lei_issuers` pages past 200, and `autocomplete` tolerates a suggestion with no record.

## 0.1.0

First release. Screens subjects against the DFAT Consolidated List and the ABF Register of
Sanctioned Sponsors from local, versioned, immutable snapshots. Four tools: `screen_subject`,
`screen_batch`, `get_record`, `dataset_status`. Refresh is a separate CLI command.

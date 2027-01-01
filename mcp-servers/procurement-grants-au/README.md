# procurement-grants-au

An [MCP](https://modelcontextprotocol.io) server for **people outside government** (suppliers, small businesses, grant
applicants and grantees, citizens, journalists) on how the Australian Government buys things and gives grants. It hands
an AI assistant the rules' own words, already found, labelled and cited, so the assistant does not have to read whole
instruments, and it works out the dates and thresholds that are easy to get wrong.

It is **not legal advice** and gives **no verdicts**: it shows what the rules say, not whether anyone complied with them.

- **Verbatim.** Every passage is the source's text exactly, with its citation (`CPR 9.7`, `PGPA Act s 23(1)`,
  `RMG 411 § Features of a grant`). Nothing is paraphrased. Where the text leaves something unstated, so does the server.
- **Offline and read-only.** The knowledge base ships in the package. No network, no model, no writes.
- **Deterministic.** The same question over the same knowledge base gives the same answer. Labels come from fixed rules
  over the text, and each names its rule. The question-and-answer pairs were reviewed by a person.

[![Australian Government procurement and grants rules MCP server](https://mcprush.com/badge/australian-government-procurement-and-grants-mcp/card.svg)](https://mcprush.com/to/australian-government-procurement-and-grants-mcp?ref=badge)

## What it covers

| Use | Sources |
| --- | --- |
| Procurement | Commonwealth Procurement Rules (17 November 2025, and the 1 July 2024 issue for earlier contracts); PGPA Act and Rule, with the amending rules not yet in a compilation; GPJR Act; Finance's Resource Management Guides 206, 400, 403, 406, 411, 414, 415, 417, 420, 422 and 423; the Contract Management Guide; the Supplier Code of Conduct; the Shadow Economy and Skills Guarantee procurement connected policies; the Environmentally Sustainable Procurement Policy; consideration of Australian businesses |
| Grants | Commonwealth Grants Rules and Principles 2024; RMG 410; GrantConnect requirements; the grants FAQ; the Commonwealth Standard and Simple Grant Agreements and their user guides; the grant opportunity guidelines templates (their rules, not their blank fields) |

`dataset_status` lists every source with its version, retrieval date and licence. Not covered: any entity's own
procurement policy or accountable authority instructions (the model instructions in RMG 206 are what entities commonly
instruct, never a particular entity's), state and territory rules, and audit reports.

## Tools

Responses are short by default (passage ids, a capped excerpt, the cite); pass `full: true` for whole texts.

| Kind | Tool | Returns |
| --- | --- | --- |
| Retrieval | `find_passages` | Passages matching words and filters (process, audience, stage, modality, function, source, operative text only), best first. The ranking is lexical: shared words, not meaning |
| | `get_passage` | One passage in full: text, cite, heading path, labels and the rule behind each, the figures it states, the provisions it cites, the defined terms it uses and where they are defined, its reading level, the passages either side |
| | `ask` | The reviewed question-and-answer pairs closest to a question. Each answer is an ordered list of passages plus fields (who, provision, threshold, time limit); there is no written answer |
| | `glossary` | Where a term is defined, quoted, and any definition taken from another instrument |
| Computed | `which_rules_apply` | Buyer type, value, category and date: whether the CPRs bind, which issue applies, the procurement and reporting thresholds with their quotations, whether Divisions 1 and 2 apply, and the duties that follow. Exemptions are listed, not decided |
| | `rules_in_force` | A date: which issue of the CPRs, the CGRPs and the GPJR Act applied, and the PGPA Rule's prescribed corporate (s 30) and listed (Schedule 1) entities as at that date, with the changes after it |
| | `deadline` | An event and its date: the time limit as the rules state it, and the date it falls on |
| Guided | `read_notice` | What a contract notice, approach to market, grant opportunity or grant award notice shows, what had to happen before it, and what it does not show |
| | `grant_requirements` | What every grant needs, by selection process and by approver (official or minister), including publication on GrantConnect |
| | `procurement_or_grant` | RMG 411's features for telling a grant from a procurement |
| | `who_can_commit` | Approval and commitment of money, delegations and records, for non-corporate and corporate entities |
| | `complaint_paths` | The entity's own complaint handling, a written complaint under the GPJR Act, and the court. The text does not say which comes first |
| | `your_obligations` | What a tenderer, supplier or grantee must do |
| | `after_award` | After a contract or grant: reporting, paying on time, the contract form, changes |
| Housekeeping | `dataset_status` | Versions, dates, counts, sources and licences, and limits |
| | `attribution` | The attribution owed for the passages used: title, publisher, URL, licence and wording |

A prompt, `procurement_question`, walks an assistant through answering from the rules' own words.

### Example

`which_rules_apply` for a department buying $200,000 of services on 15 January 2026 (abridged):

```json
{"cpr_issue": {"id": "cpr-2025", "from": "2025-11-17"},
 "procurement_threshold": {"figure": "$125,000", "citations": [{"cite": "CPR 9.7", "quote": "for non-corporate Commonwealth entities, other than for procurements of construction services, the procurement threshold is $125,000;"}]},
 "division_1_applies": true, "division_2_applies": true,
 "duties": [{"duty": "report the contract on AusTender", "time_limit": {"figure": "42 days"}}],
 "not_decided_here": [{"id": "measures_carve_out"}, {"id": "appendix_a", "label": "Appendix A exemptions"}]}
```

## Install and run

From [PyPI](https://pypi.org/project/procurement-grants-au/), with [uv](https://docs.astral.sh/uv/). `uvx` fetches and
runs the server; there is no install step:

```bash
uvx procurement-grants-au                               # stdio, for an MCP client
uvx procurement-grants-au find open tender minimum time
```

With Docker:

```bash
docker run -i --rm ghcr.io/deepcivic/procurement-grants-au:0.1.6          # stdio, for an MCP client
docker run --rm -p 8000:8000 ghcr.io/deepcivic/procurement-grants-au:0.1.6 serve --http  # stateless HTTP on /mcp
```

From source:

```bash
cd mcp-servers/procurement-grants-au
uv venv --python 3.15
uv pip install -e ".[dev]"
uv run --no-sync procurement-grants-au                  # stdio
uv run --no-sync procurement-grants-au find open tender minimum time
uv run --no-sync procurement-grants-au status
```

An MCP client configuration, with `uvx`:

```json
{"mcpServers": {"procurement-grants-au": {"command": "uvx", "args": ["procurement-grants-au"]}}}
```

or with Docker:

```json
{"mcpServers": {"procurement-grants-au": {"command": "docker", "args": ["run", "-i", "--rm", "ghcr.io/deepcivic/procurement-grants-au:0.1.6"]}}}
```

`PROCUREMENT_GRANTS_AU_KB` points the server at another knowledge base file of the same schema.

## The knowledge base

`src/procurement_grants_au/data/kb.json`, schema `procurement-grants-au/kb@2`. It is generated, never edited by hand.
Each passage is labelled by fixed rules (function, modality, process, audience, stage, the figures and defined terms it
holds) and carries its reading level (Australian year level; the target for questions is Year 9). A person reviewed
each question-and-answer pair. [PROVENANCE.md](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/procurement-grants-au/PROVENANCE.md) gives each source's version, retrieval date and licence,
how to check a passage against its source, what is left out, and which parts are judgement rather than data.

What the file holds, by section: `sources`, `attribution`, `passages` (each with its text, hash, anchor in its source,
labels and the rule behind each), `qa`, `topics` (the guided tools' sets), `parameters` (thresholds and time limits by
issue, each with its quotation), `entities` (PGPA Rule s 30 and Schedule 1), `glossary`, `binding` and `thresholds`.

[How procurement-grants-au is maintained](https://github.com/DeepCivic/civic-lab/blob/main/mcp-servers/procurement-grants-au/docs/how-it-is-maintained.md) says where the content comes from, who decides each step, and where AI is used.

## Attribution and licences

The sources are Australian Government works under Creative Commons licences; `NOTICE` lists them and `attribution`
returns each one's wording. In brief:

- Legislation from the Federal Register of Legislation, CC BY 4.0: "Sourced from the Federal Register of Legislation
  at [date]. For the latest information on Australian Government law please go to https://www.legislation.gov.au."
- **The Commonwealth Grants Rules and Principles 2024 are CC BY-NC 4.0**, as the instrument states: non-commercial use.
- Department of Finance material, CC BY 4.0: "© Commonwealth of Australia, Department of Finance".
- The Departments of the Treasury, Employment and Workplace Relations, and Climate Change, Energy, the Environment and
  Water, CC BY 4.0: title, publisher, source and licence.

The server's own code is Apache-2.0.

## Limits

- Text only as current as each source's retrieval date (`dataset_status`). The PGPA Rule compilation held is recorded
  by the Federal Register as in force until 1 January 2027; the amendments to section 30 that start that day are held, and
  `rules_in_force` applies them by date.
- Supplier payment times changed on 1 January 2027, and a search can return both the new and the earlier ones. RMG 417 sets 10
  business days. It says contracts and standing offers in place, being negotiated, or in approaches to market before that day
  stay on the earlier policy, as their own clauses set out. RMG 206 still gives 20 days, or 5 for e-invoices, and the Contract
  Management Guide still gives 5 calendar days for e-invoices. Go by when the contract was made.
- Labels are from rules and are unreviewed unless marked; the question-and-answer pairs are reviewed.
- Deadlines are counted in days from the day after the event. Whether a weekend or public holiday moves the last day
  is not decided here.
- No exemption, carve-out or entity-specific policy is decided or held.

<!-- The MCP Registry reads this line on PyPI to check who owns the package. mcp-name: io.github.DeepCivic/procurement-grants-au -->

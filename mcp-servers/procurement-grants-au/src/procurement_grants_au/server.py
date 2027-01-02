"""procurement-grants-au MCP server: verbatim passages of the Commonwealth's procurement and grants rules, with labels,
curated Q&A pairs and topic sets, and the dates and thresholds worked out. Offline, read-only, deterministic.

Run with:  procurement-grants-au                 (stdio)
           procurement-grants-au serve --http    (streamable-HTTP /mcp)
"""

from __future__ import annotations

import functools
from collections.abc import Callable
from typing import Annotated, Any, Literal, TypeVar

from mcp.types import ToolAnnotations
from pydantic import Field

try:  # mcp >= 2
    from mcp.server.mcpserver import MCPServer as _Server
    from mcp.server.mcpserver.exceptions import ToolError

    _MCP_V2 = True
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server
    from mcp.server.fastmcp.exceptions import ToolError

    _MCP_V2 = False

from . import compute as _c
from . import kb as _kb

INSTRUCTIONS = """\
Helps people outside government (suppliers, small businesses, grant applicants and grantees, citizens, journalists)
understand how the Commonwealth buys things and gives grants. Every passage is the rules' own text, verbatim, with
its citation; nothing is paraphrased. Offline and read-only.

How to use it well:
- For a plain question, try ask first: it returns reviewed question-and-answer pairs whose answers are passages.
- For a topic, use the guided tool that fits: read_notice (what a contract, approach-to-market or grant notice shows
  and does not show), grant_requirements, procurement_or_grant, who_can_commit, complaint_paths, your_obligations,
  after_award. Each returns a curated set of passages.
- For anything else, find_passages (words plus filters), then get_passage for the full text, its labels, the
  definitions it uses and the provisions it cites.
- For dates and money, which do not suit guessing: which_rules_apply (buyer type, value, category, date),
  rules_in_force (a date), deadline (an event and its date). Each gives the quotation behind every figure.
- Quote passages as they are and cite them. Where the text leaves something unstated, say so; do not fill the gap.
- Responses are short by default (ids, a capped excerpt, the cite); pass full=true for whole texts.
- attribution gives the attribution owed for the passages you used. dataset_status gives versions and limits.
- Not legal advice, and no verdicts: the server shows what the rules say, not whether anyone complied.
"""

mcp = _Server("procurement-grants-au", instructions=INSTRUCTIONS)
# Every tool here only reads, answers the same way each time and contacts nothing outside.
READS = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)
F = TypeVar("F", bound=Callable[..., Any])

Process = Literal["procurement", "grant"]
Audience = Literal["supplier", "applicant_or_grantee", "citizen"]
Stage = Literal["plan", "approach_market", "evaluate", "decide_approve", "commit", "contract_agreement",
                "manage_vary", "pay", "publish_report", "complaints_review", "close_evaluate",
                "oversight_assurance", "integrity_controls"]
Modality = Literal["obligation", "prohibition", "permission", "recommendation", "institutional"]
Function = Literal["norm", "norm_restated", "definition", "procedure", "explanation", "example", "scope", "purpose",
                   "heading", "metadata", "navigation", "table", "table_header"]
BuyerType = Literal["non_corporate", "prescribed_corporate", "prescribed_corporate_3_10", "csc_scheme_administration",
                    "other_corporate", "commonwealth_company", "excluded_bodies", "not_commonwealth"]
Event = Literal["contract_entered", "contract_amended", "open_tender_published", "grant_agreement_effective",
                "gpjr_later_day"]
Full = Annotated[bool, Field(description="Return whole passage texts instead of capped excerpts")]


def anticipated(fn: F) -> F:
    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except (ValueError, KeyError, OSError) as exc:
            raise ToolError(str(exc.args[0] if isinstance(exc, KeyError) and exc.args else exc)) from exc

    return wrapper  # type: ignore[return-value]


def _load() -> _kb.KB:
    return _kb.load()


def _view(k: _kb.KB, pid: str, full: bool) -> dict:
    p = k.get(pid)
    if full:
        e = k.expand(p)
        return {"id": pid, "cite": e["cite"], "source": e["source"], "text": e["text"]}
    return k.brief(p)


# ---- retrieval ---------------------------------------------------------------------------------------------------
@mcp.tool(title="Find passages in the rules", annotations=READS)
@anticipated
def find_passages(query: Annotated[str, Field(description="Words to look for, in plain language")],
                  process: Process | None = None, audience: Audience | None = None, stage: Stage | None = None,
                  modality: Modality | None = None, function: Function | None = None,
                  source: Annotated[str | None, Field(description="A source id from dataset_status")] = None,
                  binding_only: Annotated[bool, Field(description="Only text the source treats as operative (not front matter, notes or annotations)")] = False,
                  limit: Annotated[int, Field(ge=1, le=50)] = 10, offset: Annotated[int, Field(ge=0)] = 0,
                  full: Full = False) -> dict:
    """Passages matching the words and filters, best first (a lexical ranking: words, not meaning). Each result is an
    id, its cite and a capped excerpt; get_passage gives the rest."""
    k = _load()
    filters = {"process": process, "audience": audience, "stages": stage, "modality": modality, "function": function,
               "source": source, "binding_only": binding_only}
    if source is not None:
        k.source(source)
    allowed = None
    if any(v for v in filters.values()):
        allowed = {i for i, p in enumerate(k.passages) if k.matches(p, filters)}
    hits = k.index.search(query, allowed)
    page = hits[offset: offset + limit]
    return {"query": query, "filters": {f: v for f, v in filters.items() if v}, "total": len(hits),
            "offset": offset, "results": [{**_view(k, k.passages[i]["id"], full), "score": s} for s, i in page],
            "ranking": "BM25 over words in each passage's text, cite and headings"}


@mcp.tool(title="Get a passage in full", annotations=READS)
@anticipated
def get_passage(id: Annotated[str, Field(description="A passage id, e.g. 'CPR|seg:332|0-133'")]) -> dict:
    """One passage in full: its text, cite, heading path, labels (each with the rule that gave it), the figures it
    states, the provisions it cites, the defined terms it uses (with where they are defined), its reading level, the
    passages either side of it, and its source."""
    k = _load()
    e = k.expand(k.get(id))
    terms = []
    for t in e.get("terms", []):
        defs = [g for g in k.glossary if g["term"].lower() == t["term"].lower() and g["source"] == t["defined_in"]["source"]]
        terms.append({**t, "definition_passages": [g["passage"] for g in defs]})
    rl = e.get("reading_level")
    return {"id": id, "cite": e["cite"], "source": k.cite_source(e["source"]), "path": e["path"], "kind": e["kind"],
            "region": e["region"], "binding": e["binding"], "text": e["text"], "sha256": e["sha256"],
            "labels": e["labels"], "label_rules": e["label_rules"], "labels_reviewed": e.get("labels_reviewed", []),
            "holders": e.get("holders", []), "figures": e.get("figures", []), "cites": e.get("cites", []),
            "terms": terms, "reading_level": {"year": rl[0], "grade": rl[1]} if rl else None,
            "neighbours": k.neighbours(id), "anchor": e["anchor"],
            "note": "Labels are unreviewed unless labels_reviewed lists them."}


@mcp.tool(title="Ask a reviewed question", annotations=READS)
@anticipated
def ask(question: Annotated[str, Field(description="A question in plain words")],
        limit: Annotated[int, Field(ge=1, le=10)] = 3, full: Full = False) -> dict:
    """The reviewed question-and-answer pairs closest to a question (by the words they share). Each answer is a list
    of passages in order, with structured fields (who, provision, threshold, time limit, order). There is no written
    answer: the passages are the answer."""
    k = _load()
    hits = k.qa_index.search(question)[:limit]
    out = []
    for s, i in hits:
        q = k.qa[k.qa_ids[i]]
        out.append({"id": q["id"], "question": q["question"], "score": s, "fields": q["fields"],
                    "review": q["review"], "passages": [_view(k, a, full) for a in q["answer"]]})
    return {"question": question, "pairs": out,
            "note": None if out else "No pair shares words with this question; try find_passages or a guided tool."}


@mcp.tool(title="Look up a defined term", annotations=READS)
@anticipated
def glossary(term: Annotated[str, Field(description="A defined term, e.g. 'relevant money'")]) -> dict:
    """Where a term is defined: the defining passage, quoted, with its source, and any definition it takes from
    another instrument as that instrument declares."""
    k = _load()
    t = term.strip().lower()
    exact = [g for g in k.glossary if g["term"].lower() == t]
    hits = exact or [g for g in k.glossary if t in g["term"].lower()][:20]
    return {"term": term, "match": "exact" if exact else ("contains" if hits else "none"),
            "entries": [{**g, "source": k.cite_source(g["source"]), "text": k.expand(k.get(g["passage"]))["text"]}
                        for g in hits]}


# ---- computed ----------------------------------------------------------------------------------------------------
@mcp.tool(title="Work out which rules apply", annotations=READS)
@anticipated
def which_rules_apply(buyer_type: Annotated[BuyerType, Field(description="What kind of body is buying; rules_in_force lists the named entities")],
                      value: Annotated[float | None, Field(description="Estimated value, AUD, GST inclusive, over the life of the contract")] = None,
                      category: Literal["other", "construction"] = "other",
                      date: Annotated[str | None, Field(description="YYYY-MM-DD; defaults to the knowledge base's as-at date")] = None) -> dict:
    """Whether the CPRs bind this buyer, which issue applies on the date, the procurement and reporting thresholds with
    their quotations, whether Division 1 and Division 2 apply at the value, and the duties that follow (reporting and
    its time limit; the Australian-business band). Exemptions and the CPR 2.6 carve-out are listed, not decided."""
    return _c.which_rules_apply(_load(), buyer_type, value, category, date)


@mcp.tool(title="List the rules in force on a date", annotations=READS)
@anticipated
def rules_in_force(date: Annotated[str | None, Field(description="YYYY-MM-DD; defaults to the knowledge base's as-at date")] = None) -> dict:
    """Which issue of the CPRs, the CGRPs and the GPJR Act applied on a date, and the PGPA Rule's prescribed corporate
    entities and listed entities as at that date, with the amendments held applied by their dates."""
    return _c.rules_in_force(_load(), date)


@mcp.tool(title="Work out a reporting deadline", annotations=READS)
@anticipated
def deadline(event: Event, date: Annotated[str, Field(description="The date of the event, YYYY-MM-DD")]) -> dict:
    """A time limit from an event: the limit as the rules state it (quoted), and the date it falls on, counted in days.
    Events: contract_entered and contract_amended (AusTender reporting), open_tender_published (minimum time for
    submissions), grant_agreement_effective (GrantConnect publication), gpjr_later_day (GPJR Act injunction)."""
    return _c.deadline(_load(), event, date)


# ---- guided ------------------------------------------------------------------------------------------------------
def _topic(tool: str, key: dict, full: bool) -> dict:
    k = _load()
    t = k.topics[tool]
    for name, want in key.items():
        allowed = t["inputs"].get(name)
        if want is not None and allowed is not None and want not in allowed:
            raise ValueError(f"{name} must be one of {allowed}")
    sets = [s for s in t["sets"] if all(key.get(n) == v for n, v in s["key"].items())]
    out = []
    for s in sets:
        item = {"key": s["key"], "groups": {g: [_view(k, a, full) for a in ids] for g, ids in s["groups"].items()},
                "qa": [{"id": q, "question": k.qa[q]["question"]} for q in s.get("qa", []) if q in k.qa]}
        if s.get("paths"):
            item["paths"] = s["paths"]
        if s.get("visibility"):
            item["visibility"] = s["visibility"]
        if s.get("reading_level"):
            item["reading_level"] = s["reading_level"]
        out.append(item)
    return {"tool": tool, "inputs": {n: v for n, v in key.items() if v is not None}, "sets": out,
            "note": "Curated passage sets, verbatim. ask(question) or get_passage(id) for more."}


@mcp.tool(title="Explain a published notice", annotations=READS)
@anticipated
def read_notice(notice: Literal["contract_notice", "approach_to_market", "grant_opportunity", "grant_award"], full: Full = False) -> dict:
    """What a published notice must show, what had to happen before it, and what it does not show (visibility of each
    step: on the notice, published elsewhere, on request, not public, or unstated by the text)."""
    return _topic("read_notice", {"notice": notice}, full)


@mcp.tool(title="Get grant requirements", annotations=READS)
@anticipated
def grant_requirements(selection: Literal["open_competitive", "targeted_competitive", "non_competitive", "one_off_ad_hoc"] | None = None,
                       approver: Literal["official", "minister"] | None = None, full: Full = False) -> dict:
    """What the CGRPs and RMG 410 require of the agency for every grant, by selection process and by approver, including
    publication on GrantConnect."""
    return _topic("grant_requirements", {"selection": selection, "approver": approver}, full)


@mcp.tool(title="Tell a procurement from a grant", annotations=READS)
@anticipated
def procurement_or_grant(full: Full = False) -> dict:
    """RMG 411's features for telling a grant from a procurement, the hard cases, and which rules follow from each."""
    return _topic("procurement_or_grant", {}, full)


@mcp.tool(title="Show who can commit money", annotations=READS)
@anticipated
def who_can_commit(buyer_type: Literal["non_corporate", "corporate"], full: Full = False) -> dict:
    """Who may approve spending and enter into an arrangement: the power, delegations, the record, officials' duties
    and the minister's role. The model instructions are what entities commonly instruct, not any entity's own."""
    return _topic("who_can_commit", {"buyer_type": buyer_type}, full)


@mcp.tool(title="Show how to complain", annotations=READS)
@anticipated
def complaint_paths(full: Full = False) -> dict:
    """A supplier's routes: the entity's own complaint handling, a written complaint under the GPJR Act, and the court.
    The text does not say which comes first."""
    return _topic("complaint_paths", {}, full)


@mcp.tool(title="Show your obligations", annotations=READS)
@anticipated
def your_obligations(role: Literal["tenderer", "supplier", "grantee"], full: Full = False) -> dict:
    """What a tenderer, supplier or grantee must do: who may bid, declarations, the tax record, skills and sustainability
    requirements, and what a grant agreement may require."""
    return _topic("your_obligations", {"role": role}, full)


@mcp.tool(title="Show what happens after award", annotations=READS)
@anticipated
def after_award(kind: Literal["contract", "grant"], full: Full = False) -> dict:
    """After a contract or grant: reporting and its time limits, paying on time, the contract form, and changes and
    their reporting."""
    return _topic("after_award", {"kind": kind}, full)


# ---- housekeeping ------------------------------------------------------------------------------------------------
@mcp.tool(title="Show sources and dates", annotations=READS)
@anticipated
def dataset_status() -> dict:
    """Versions, dates, counts, the sources and their licences, and what this server does not do. Static material is
    given here once, not in every response."""
    k = _load()
    rif = _c.rules_in_force(k, None)
    return {"server_version": __import__("procurement_grants_au").__version__, "schema": _kb.SCHEMA, "as_at": k.as_at,
            "counts": {"sources": len(k.sources), "passages": len(k.passages), "qa_pairs": len(k.qa),
                       "topic_sets": sum(len(t["sets"]) for t in k.topics.values()), "parameters": len(k.parameters),
                       "glossary": len(k.glossary)},
            "sources": [{"id": s["id"], "short": s["short"], "title": s["title"], "publisher": s["publisher"],
                         "scope": s["scope"], "licence": s["licence"], "retrieved": s["retrieved"],
                         "passages": s["passages"]} for s in k.sources.values()],
            "issues": rif["issues"], "notes": rif["notes"], "about": k.about,
            "limits": ["Verbatim text only: where a source leaves something unstated, so does this server.",
                       "Labels come from deterministic rules over the text and are unreviewed unless marked; the Q&A "
                       "pairs were reviewed by a person.",
                       "Ranking is lexical (shared words), not semantic.",
                       "No exemption, carve-out or entity's own policy is decided or held.",
                       "Not legal advice, and no verdict on whether anyone complied."]}


@mcp.tool(title="Get the attribution to show", annotations=READS)
@anticipated
def attribution(passage_ids: Annotated[list[str] | None, Field(description="Passages you used; omit for every source")] = None) -> dict:
    """The attribution owed for the sources behind the given passages (or all): title, publisher, URL, licence and
    the wording to use."""
    k = _load()
    if passage_ids:
        sids = sorted({k.get(p)["source"] for p in passage_ids})
    else:
        sids = list(k.sources)
    return {"attribution": [k.attribution_by_source[s] for s in sids]}


# ---- prompts -----------------------------------------------------------------------------------------------------
@mcp.prompt()
def procurement_question(question: str) -> str:
    """Answer a question about Commonwealth procurement or grants from the rules' own words."""
    return f"""Answer this from the Commonwealth's procurement and grants rules: {question}

1. ask(question). If a reviewed pair fits, use its passages in their order.
2. Otherwise use the guided tool that fits, or find_passages then get_passage.
3. For values, thresholds and dates use which_rules_apply, rules_in_force or deadline; do not work them out yourself.
4. Quote the passages you rely on with their cites. Say plainly what the text does not say.
5. End with attribution(passage_ids) for the passages you quoted. This is not legal advice."""


def _serve_http(host: str, port: int) -> None:
    # Stateless: no request depends on an earlier one, so a host can run several copies, or restart one, mid-conversation.
    if _MCP_V2:
        mcp.run("streamable-http", host=host, port=port, stateless_http=True)
        return
    mcp.settings.host, mcp.settings.port = host, port
    mcp.settings.stateless_http = True
    if host not in ("127.0.0.1", "localhost", "::1"):
        # 1.x chose its localhost-only Host check when the server object was built, before the host was known. Left on,
        # it answers 421 to every client that uses the real hostname. 2.x makes this choice itself, from the host.
        mcp.settings.transport_security = None
    mcp.run(transport="streamable-http")


def main(http: bool = False, host: str = "127.0.0.1", port: int = 8000) -> None:
    if http:
        _serve_http(host, port)
    else:
        mcp.run()

"""Sanctions MCP server: screening against Australian sanctions data, offline.

Run with:  python -m sanctions_au.server          (stdio)
           python -m sanctions_au.server --http   (streamable-HTTP, stateless, /mcp)
"""

from __future__ import annotations

import functools
import inspect
import os
import sys
from collections.abc import Callable
from contextvars import ContextVar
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

from . import config, gleif_tools, store
from .service import MAX_BATCH, Screener, Subject, SubjectType, unrecognised_warning

_SCREENING = """\
Screens people, organisations, vessels and sponsors against two Australian sources, using locally held
snapshots: the DFAT Consolidated List (sanctions designations) and the ABF Register of Sanctioned Sponsors.
Screening makes no network call, and nothing about a subject leaves this machine.

- Results are potential matches, never legal conclusions. Do not tell the user a subject IS sanctioned,
  or is clear. Present each match with why it was returned (matched_on), what disagrees (conflicts),
  and its confidence. Confidence is a rule-based summary of how many checks agree, not a probability.
- Read `status` per source: potential_match, no_match, insufficient_information (say what to add),
  not_applicable, or dataset_unavailable. 'overall' is 'incomplete' when any source could not be
  screened in full, so never present it as a clear result. In a batch, 'invalid_input' means that subject
  was not screened: report its error.
- Always report dataset_versions and any warnings (stale data, the ABF's monthly update lag, pending
  review). A 'no match' on stale data is weak: say so.
- Supply as much as you have: name, aliases, date of birth (year compared), country, address, passport
  or other identifier, IMO (vessels), ABN/ACN (sponsors). More detail separates real matches from
  coincidences. A name alone never reaches 'high'.
- screen_batch screens up to 100 subjects in one call. get_record returns the full record for a match.
- The data is refreshed outside the server with `sanctions-au refresh`; dataset_status says how old it is.
"""

_GLEIF = """\
Twelve GLEIF tools look up Legal Entity Identifiers (lei_lookup, validate_lei, batch_lei_lookup, search_entity,
search_by_bic, search_by_isin, search_by_country, get_relationships, autocomplete, get_lei_issuer,
list_lei_issuers, get_reporting_exceptions). Unlike screening, they send what you ask about to api.gleif.org;
the operator has turned them on. An LEI match is identity information, not a sanctions result. An entity having
no parent is normal and is explained by get_reporting_exceptions.
"""


def build_instructions() -> str:
    """Describe only the tool groups the operator has turned on."""
    bodies, bodies_from = [], []
    if config.screening_enabled():
        bodies.append(_SCREENING)
        bodies_from += ["DFAT", "the ABF"]
    if config.gleif_enabled():
        bodies.append(_GLEIF)
        bodies_from.append("GLEIF")
    sources = ", ".join(bodies_from) + (", " if bodies_from else "")
    parts = [f"Unofficial: not affiliated with or endorsed by {sources}or the Commonwealth.\n", *bodies]
    if not bodies:
        parts.append("No tools are enabled. The operator has turned off both screening and GLEIF lookups.\n")
    return "\n".join(parts)


INSTRUCTIONS = build_instructions()

# Arguments of the current screen_subject call that it has no parameter for.
_unrecognised: ContextVar[tuple[str, ...]] = ContextVar("unrecognised", default=())


class _SanctionsServer(_Server):
    """The SDK drops unknown arguments before a tool runs. Screening has to report them: a birth date sent as "dob"
    would otherwise look as if it had been compared."""

    async def call_tool(self, name: str, arguments: dict[str, Any], *args: Any, **kwargs: Any) -> Any:
        unknown = sorted(set(arguments) - set(inspect.signature(screen_subject).parameters)) if name == "screen_subject" else []
        token = _unrecognised.set(tuple(unknown))
        try:
            return await super().call_tool(name, arguments, *args, **kwargs)
        finally:
            _unrecognised.reset(token)


mcp = _SanctionsServer("sanctions", instructions=INSTRUCTIONS)
_screener: Screener | None = None
_HTTP = False
F = TypeVar("F", bound=Callable[..., Any])


def screener() -> Screener:
    global _screener
    if _screener is None:
        _screener = Screener()
        _screener.hosted = _HTTP
    return _screener


def anticipated(fn: F) -> F:
    """Report expected failures (bad input, a missing or damaged dataset) with their message.
    MCP SDKs hide the text of any other exception."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except ValueError as exc:  # includes store.DatasetError
            raise ToolError(str(exc)) from exc

    return wrapper  # type: ignore[return-value]


def screening_tool(title: str) -> Callable[[F], F]:
    """Offer a screening tool to the client only if screening is enabled. The function itself always exists."""
    # Each one only reads the datasets already here, answers the same way each time and contacts nothing outside.
    reads = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)
    return mcp.tool(title=title, annotations=reads) if config.screening_enabled() else lambda fn: fn


Sources = Literal["all", "dfat", "abf"]
SOURCES_HELP = "all (default), dfat (Consolidated List only) or abf (Register of Sanctioned Sponsors only)."


@screening_tool("Screen one name against sanctions lists")
@anticipated
def screen_subject(
    name: Annotated[str | None, Field(description="Person, organisation, vessel or sponsor name.")] = None,
    aliases: Annotated[list[str] | None, Field(description="Other names to screen as well.")] = None,
    subject_type: Annotated[SubjectType, Field(description="individual, organisation, vessel, sponsor or any. "
                                                           "Narrows DFAT; vessels are not screened against the ABF.")] = "any",
    date_of_birth: Annotated[str | None, Field(description="Year or full date. Only the year is compared.")] = None,
    country: Annotated[str | None, Field(description="Nationality or country, as a country name.")] = None,
    address: Annotated[str | None, Field(description="Address or place; matched on shared words.")] = None,
    identifier: Annotated[str | None, Field(description="Passport or other identifier number, at least six "
                                                        "letters and digits.")] = None,
    imo: Annotated[str | None, Field(description="Vessel IMO number.")] = None,
    abn: Annotated[str | None, Field(description="ABN, for sponsors.")] = None,
    acn: Annotated[str | None, Field(description="ACN, for sponsors.")] = None,
    sanctioned_from: Annotated[str | None, Field(description="ABF only: earliest sanction date, YYYY-MM-DD.")] = None,
    sanctioned_to: Annotated[str | None, Field(description="ABF only: latest sanction date, YYYY-MM-DD.")] = None,
    sources: Annotated[Sources, Field(description=SOURCES_HELP)] = "all",
) -> dict[str, Any]:
    """Screen one subject against the DFAT Consolidated List and/or the ABF Register of Sanctioned Sponsors.

    Returns, per source, a status (potential_match, no_match, insufficient_information, not_applicable or
    dataset_unavailable) and any potential matches, each with why it matched, what conflicts, a confidence
    level and the record. Also returns the dataset versions used, warnings and a disclaimer. These are
    potential matches for human review, never a legal conclusion.
    """
    subject = Subject(name=name, aliases=aliases or [], subject_type=subject_type, date_of_birth=date_of_birth,
                      country=country, address=address, identifier=identifier, imo=imo, abn=abn, acn=acn,
                      sanctioned_from=sanctioned_from, sanctioned_to=sanctioned_to)
    s = screener()
    now, datasets = store.now(), s.datasets(sources)
    out = {**s.screen(subject, sources, now, datasets), **s.envelope(sources, now, datasets)}
    if unknown := list(_unrecognised.get()):
        out["unrecognised_fields"] = unknown
        out["warnings"].append(unrecognised_warning(unknown))
    return out


@screening_tool("Screen many names against sanctions lists")
@anticipated
def screen_batch(
    subjects: Annotated[list[Subject], Field(description=f"1 to {MAX_BATCH} subjects. Give each a `ref` of your own "
                                                         "to join results back to your list.", min_length=1,
                                             max_length=MAX_BATCH)],
    sources: Annotated[Sources, Field(description=SOURCES_HELP)] = "all",
) -> dict[str, Any]:
    """Screen up to 100 subjects in one call, for onboarding, supplier review or periodic rescreening.

    Results come back in input order with a summary count per overall status. A subject with invalid input
    (for example a badly formatted date) gets overall 'invalid_input' and an error, and the rest are still
    screened. Dataset versions, warnings and the disclaimer appear once for the whole batch.
    """
    return screener().screen_many(subjects, sources)


@screening_tool("Get a sanctions listing in full")
@anticipated
def get_record(
    source: Annotated[Literal["dfat", "abf"], Field(description="Which dataset the record is in.")],
    record_id: Annotated[str, Field(description="record_id from a screening result.")],
) -> dict[str, Any]:
    """Get the full stored record for a match, including every alias for a DFAT listing.

    Record ids belong to one dataset version. After a refresh, screen again for current ids.
    """
    return screener().record(source, record_id)


@screening_tool("Show list versions and age")
@anticipated
def dataset_status() -> dict[str, Any]:
    """Which datasets are installed: version, record count, when each was last confirmed against the
    published source, its age, whether it is stale, and the SHA-256 of the source file it came from."""
    return screener().status()


gleif_tools.register(mcp, anticipated)
if not (config.screening_enabled() or config.gleif_enabled()):
    print("sanctions-au: both tool groups are switched off, so this server offers no tools. "
          f"Set {config.SCREENING_ENV} or {config.GLEIF_ENV}.", file=sys.stderr)


def main() -> None:
    """Serve over stdio, or streamable-HTTP (stateless, /mcp) with --http or MCP_TRANSPORT=http
    on HOST (default 127.0.0.1) and PORT (default 8000)."""
    global _HTTP
    http = _HTTP = "--http" in sys.argv or os.getenv("MCP_TRANSPORT", "").lower() in ("http", "streamable-http")
    if not http:
        mcp.run()
        return
    host, port = os.getenv("HOST", "127.0.0.1"), int(os.getenv("PORT", "8000"))
    if _MCP_V2:
        mcp.run("streamable-http", host=host, port=port, stateless_http=True)
    else:
        mcp.settings.host, mcp.settings.port = host, port
        mcp.settings.stateless_http = True
        if host not in ("127.0.0.1", "localhost", "::1"):
            # 1.x chose its localhost-only Host check when the server object was built, before the host was known. Left on,
            # it answers 421 to every client that uses the real hostname. 2.x makes this choice itself, from the host.
            mcp.settings.transport_security = None
        mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()

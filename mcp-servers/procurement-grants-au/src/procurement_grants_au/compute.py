"""The computed tools: which rules bind a buyer at a value and date, which issue of the rules applied on a date, and
when a time limit falls. Dates and arithmetic over figures quoted from the rules; every figure comes with its
quotation and the passages it is taken from. No clock: a date not given is the knowledge base's own `as_at`.

What these do not decide: whether an Appendix A exemption or the CPR 2.6 carve-out applies, how a value was
estimated, or how a weekend or public holiday moves a last day. Each answer says so where it matters.
"""

from __future__ import annotations

import datetime as dt
import re

from .kb import KB

# How each `bound` value in the binding table reads (who the CPRs bind, and from what value). A value not listed
# here stops the tool, so a change in the knowledge base cannot be read the wrong way.
BOUND = {
    "yes": {"cprs_apply": "always", "division_1": "always"},
    "yes, for that function only": {"cprs_apply": "always", "division_1": "always"},
    "yes, at or above the procurement threshold": {"cprs_apply": "at_threshold", "division_1": "at_threshold"},
    "no": {"cprs_apply": "never", "division_1": "never"},
}
CATEGORIES = ("other", "construction")


def day(s: str | None, kb: KB) -> dt.date:
    if s is None:
        return dt.date.fromisoformat(kb.as_at)
    try:
        return dt.date.fromisoformat(s)
    except ValueError as e:
        raise ValueError(f"date {s!r} is not YYYY-MM-DD") from e


def issue_on(kb: KB, family: str, d: dt.date) -> dict | None:
    for i in kb.issues.get(family, []):
        if dt.date.fromisoformat(i["from"]) <= d and (i["to"] is None or d <= dt.date.fromisoformat(i["to"])):
            return i
    return None


def _citations(cits: list[dict]) -> list[dict]:
    return [{k: c[k] for k in ("cite", "provision", "pinpoint", "quote", "passages", "source") if c.get(k)} for c in cits]


def period(kb: KB, pid: str, issue: str) -> dict | None:
    prm = kb.parameters.get(pid)
    if not prm:
        return None
    for per in prm["periods"]:
        if per["issue"] == issue:
            return {"figure": per["figure"], "value": per["value"], "unit": prm["unit"],
                    "derived": per.get("derived"), "citations": _citations(per["citations"])}
    return None


def which_rules_apply(kb: KB, buyer_type: str, value: float | None, category: str, date: str | None) -> dict:
    bts = {b["id"]: b for b in kb.binding["buyer_types"]}
    if buyer_type not in bts:
        raise ValueError(f"buyer_type must be one of {sorted(bts)}")
    if category not in CATEGORIES:
        raise ValueError(f"category must be one of {CATEGORIES}")
    if value is not None and value < 0:
        raise ValueError("value must be zero or more (AUD, GST inclusive)")
    d = day(date, kb)
    bt = bts[buyer_type]
    reading = BOUND.get(bt["bound"])
    if reading is None:
        raise ValueError(f"the knowledge base says {buyer_type} is bound {bt['bound']!r}, which this server does not "
                         "know how to read; update the server")
    out: dict = {"buyer_type": buyer_type, "label": bt["label"], "date": d.isoformat(),
                 "date_given": date is not None, "bound": bt["bound"], "explanation": bt["explanation"],
                 "citations": _citations(bt.get("citations", []))}
    if reading["cprs_apply"] == "never":
        out["cprs_apply"] = False
        return out
    issue = issue_on(kb, "cpr", d)
    if issue is None:
        raise ValueError(f"no issue of the CPRs in this knowledge base applied on {d}; it holds "
                         + ", ".join(f"{i['id']} from {i['from']}" for i in kb.issues["cpr"]))
    out["cpr_issue"] = {"id": issue["id"], "source": issue["source"], "from": issue["from"], "to": issue["to"]}
    prof = bt["profile"]
    proc = period(kb, f"procurement_threshold.{prof}.{category}", issue["id"])
    rep = period(kb, f"reporting_threshold.{prof}.{category}", issue["id"])
    out["procurement_threshold"], out["reporting_threshold"] = proc, rep
    out["divisions"] = bt.get("divisions")
    if value is None:
        out["note"] = "Give a value (AUD, GST inclusive) to compare with the thresholds."
        return out
    at_proc = proc is not None and value >= proc["value"]
    at_rep = rep is not None and value >= rep["value"]
    applies = reading["cprs_apply"] == "always" or at_proc
    out["value"] = value
    out["cprs_apply"] = applies
    out["division_1_applies"] = applies
    out["division_2_applies"] = applies and at_proc
    out["at_or_above_procurement_threshold"] = at_proc
    duties = []
    if applies and at_rep:
        lim = period(kb, "reporting_deadline.austender_contract", issue["id"])
        duties.append({"duty": "report the contract on AusTender", "because": f"value at or above the reporting "
                       f"threshold ({rep['figure']})", "time_limit": lim})
    band = period(kb, "australian_business_band.lower", issue["id"])
    if applies and band and not at_proc and value >= band["value"] and prof in kb.thresholds["profiles"]:
        below = [b for b in kb.thresholds["profiles"][prof].get("below_threshold", []) if value >= b["from"]]
        for b in below:
            duties.append({"duty": b["rule"], "because": f"value from {b['figure']} up to the procurement threshold",
                           "citations": _citations(b["citations"])})
    out["duties"] = duties
    out["not_decided_here"] = [{"id": e["id"], "label": e["label"], "explanation": e["explanation"],
                                "citations": _citations(e.get("citations", []))} for e in kb.binding["exceptions"]]
    out["valuation"] = [{"id": v["id"], "rule": v["rule"]} for v in kb.thresholds["valuation"]]
    if kb.thresholds.get("issue") != issue["id"]:
        out["valuation_note"] = (f"The valuation rules above are read from {kb.thresholds.get('issue')}; the "
                                 f"thresholds are those of {issue['id']}.")
    return out


def _in_force(e: dict, d: dt.date) -> bool:
    """An entity list entry applies from its in_force_from day (inclusive) until its in_force_to day (exclusive)."""
    f, t = e.get("in_force_from"), e.get("in_force_to")
    return not (f and d < dt.date.fromisoformat(f)) and not (t and d >= dt.date.fromisoformat(t))


def _changes_after(e: dict, d: dt.date) -> bool:
    """The entry is inserted or ends after this day, so the list on this day is not the list for good."""
    f, t = e.get("in_force_from"), e.get("in_force_to")
    return bool((f and d < dt.date.fromisoformat(f)) or (t and d < dt.date.fromisoformat(t)))


def rules_in_force(kb: KB, date: str | None) -> dict:
    d = day(date, kb)
    issues = {}
    for fam, label in (("cpr", "Commonwealth Procurement Rules"), ("cgrg", "Commonwealth Grants Rules and Principles"),
                       ("gpjr", "Government Procurement (Judicial Review) Act"), ("pgpa", "PGPA Act compilation")):
        i = issue_on(kb, fam, d)
        issues[fam] = ({"label": label, "id": i["id"], "source": i["source"], "from": i["from"], "to": i["to"],
                        **({"caveat": "Only this compilation is held; earlier compilations are not."}
                           if i.get("earlier") == "caveat" else {})}
                       if i else {"label": label, "held": False,
                                  "note": "No issue in this knowledge base applied on this date."})
    listed = [{"clause": e["clause"], "name": e["name"], "source": e["source"]}
              for e in kb.entities["listed"]["entities"] if _in_force(e, d)]
    pending = [e for e in kb.entities["listed"]["entities"] if _changes_after(e, d)]
    s30 = kb.entities["prescribed_corporate"]
    prescribed = [{"item": e["item"], "name": e["name"], "source": e.get("source", s30["source"])}
                  for e in s30["entities"] if _in_force(e, d)]
    s30_pending = [e for e in s30["entities"] if _changes_after(e, d)]
    # A knowledge base whose s 30 entries carry no dates holds one compilation's list only, so say so rather than
    # imply the list was checked against later amendments.
    s30_dated = any("in_force_from" in e or "in_force_to" in e for e in s30["entities"])
    rule = kb.sources.get("pgpa-rule", {})
    notes = []
    rt = rule.get("register_in_force_to")
    if rt and d >= dt.date.fromisoformat(rt):
        notes.append(f"The PGPA Rule compilation held here ({rule.get('register_id')}) is recorded by the Federal "
                     f"Register as in force until {rt}; no later compilation is held. The entity lists apply the "
                     "amending instruments held here, by their dates.")
    return {"date": d.isoformat(), "date_given": date is not None, "issues": issues,
            "prescribed_corporate": {"pinpoint": "PGPA Rule s 30", "count": len(prescribed), "entities": prescribed,
                                     "changes_after_this_date": [{"item": e["item"], "name": e["name"],
                                                                  "from": e.get("in_force_from"), "to": e.get("in_force_to"),
                                                                  "by": e.get("repealed_by") or e.get("source", s30["source"])}
                                                                 for e in s30_pending],
                                     **({} if s30_dated else
                                        {"note": "As in the compilation held; amendments to s 30 are not tracked by date."})},
            "listed_entities": {"pinpoint": "PGPA Rule Sch 1", "count": len(listed), "entities": listed,
                                "changes_after_this_date": [{"clause": e["clause"], "name": e["name"],
                                                             "from": e.get("in_force_from"), "to": e.get("in_force_to"),
                                                             "by": e.get("repealed_by") or e["source"]} for e in pending]},
            "notes": notes}


# What `deadline` can work out: the event a time limit runs from, and the parameter that holds the limit.
EVENTS = {
    "contract_entered": {"limit": "reporting_deadline.austender_contract", "family": "cpr",
                         "what": "report the contract on AusTender (if at or above the reporting threshold)"},
    "contract_amended": {"limit": "reporting_deadline.austender_amendment", "family": "cpr",
                         "what": "report the amendment on AusTender"},
    "open_tender_published": {"limit": "tender_period.open_minimum", "family": "cpr",
                              "what": "the earliest an open tender may close (the minimum time for submissions)",
                              "related": ["tender_period.open_reduced_minimum", "tender_period.open_extension"]},
    "grant_agreement_effective": {"limit": "reporting_deadline.grantconnect_grant", "family": "cgrg",
                                  "what": "publish the grant (or its variation) on GrantConnect"},
    "gpjr_later_day": {"limit": "application_limit.gpjr_injunction", "family": "gpjr",
                       "what": "apply for an injunction under the GPJR Act; the date to give is the later of the days "
                               "the Act lists (see the quotation)"},
}


def _days(iso: str) -> int:
    m = re.fullmatch(r"P(\d+)D", iso)
    if not m:
        raise ValueError(f"time limit {iso!r} is not a number of days")
    return int(m.group(1))


def deadline(kb: KB, event: str, date: str) -> dict:
    if event not in EVENTS:
        raise ValueError(f"event must be one of {sorted(EVENTS)}")
    e = EVENTS[event]
    d = day(date, kb)
    issue = issue_on(kb, e["family"], d)
    if issue is None:
        raise ValueError(f"no issue of the rules for this event in this knowledge base applied on {d}")
    lim = period(kb, e["limit"], issue["id"])
    if lim is None:
        raise ValueError(f"{issue['id']} holds no {e['limit']}")
    n = _days(lim["value"])
    out = {"event": event, "what": e["what"], "date": d.isoformat(), "rules": issue["id"],
           "time_limit": {"figure": lim["figure"], "days": n, "citations": lim["citations"]},
           "falls_on": (d + dt.timedelta(days=n)).isoformat(),
           "counting": f"{n} days counted from the day after {d.isoformat()}. The quotation governs how the period is "
                       "read; if the last day is a weekend or public holiday, other rules may move it, and this "
                       "server does not decide that."}
    rel = []
    for r in e.get("related", []):
        x = period(kb, r, issue["id"])
        if x:
            rel.append({"limit": r, "figure": x["figure"], "days": _days(x["value"]), "citations": x["citations"]})
    if rel:
        out["related"] = rel
        reduced = next((x for x in rel if x["limit"] == "tender_period.open_reduced_minimum"), None)
        if reduced:
            out["reduced_earliest"] = (d + dt.timedelta(days=reduced["days"])).isoformat()
            out["reduced_note"] = "Only in the circumstances the reduced-minimum quotation states."
    return out

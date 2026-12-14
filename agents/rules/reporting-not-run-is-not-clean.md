---
title: A check that did not run must say so
impact: HIGH
impactDescription: Silence reads as clean, and clean is a claim
tags: reporting, honesty, offline
---

## A check that did not run must say so

**Impact: HIGH**

Every server here works offline by default, and some features are off until the user turns
them on: abr-au's live ABR web services need a GUID, privacy-review-au's `probe_deployment`
makes network requests, and a scan skips file types it doesn't read. That is correct. The
failure is output that lets "did not run" look like "found nothing".

Keep three outcomes distinct in what a tool returns:

| Outcome | Meaning | Say |
| :--- | :--- | :--- |
| Ran, found nothing | Looked and saw no issue | "No findings" |
| Not applicable | Nothing to look at (no infrastructure code, no web pages) | "Not applicable: no Terraform in scope" |
| Not run | Could have applied, but was off, failed or was unreachable | "Not run: live lookup disabled. Status unknown, not clean" |

A missing GUID, a blocked network or an absent index is a fact about the environment, not
an error to swallow and not a pass.

**Incorrect (an unreachable service is indistinguishable from a clean result):**

```python
try:
    live = fetch_live(abn)
except httpx.HTTPError:
    live = {}
return {"cancelled": live.get("cancelled", False)}
```

**Correct:**

```python
try:
    live = fetch_live(abn)
except httpx.HTTPError as e:
    return {"cancelled": None, "not_run": f"ABR web service unreachable ({type(e).__name__})",
            "caveat": "Status unknown; check the offline index or retry."}
```

**Off by default is a statement about the environment, never about the risk.** Turning a
feature on must be one documented step, and the output must name it.

Enforced by: review.

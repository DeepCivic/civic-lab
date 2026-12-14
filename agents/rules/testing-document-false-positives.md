---
title: Document a detector's false-positive classes and limits
impact: HIGH
impactDescription: Undocumented noise gets the whole tool switched off
tags: testing, documentation
---

## Document a detector's false-positive classes and limits

**Impact: HIGH**

A server that scans code or documents must say where its detectors are known to misfire and
what they can't see. Put it in the server's README, next to the suppression marker.

When users can't tell a known false positive from a real finding, they suppress everything
or stop using the tool. Either way it still looks like coverage while checking nothing.

**Incorrect:**

```markdown
## Limits
Some false positives are possible.
```

**Correct:**

```markdown
## Known false positives

- **Parameterised queries built through a helper.** `injection-sink` matches string
  construction reaching `execute()`; a helper that safely interpolates a table name will be
  flagged. Suppress the line with `ism-review: ignore` and a comment naming the reason.
- **Test fixtures.** Deliberately vulnerable code under `tests/` matches.

## What this cannot tell you

Regex detectors see one line at a time. They don't follow data flow, so they miss injection
assembled across functions, and they read no language outside the listed file types.
```

Fixtures confirm a detector does what its author intended. They say nothing about its
false-positive rate on real code, which takes running it over real repositories and
recording what came back.

Enforced by: review.

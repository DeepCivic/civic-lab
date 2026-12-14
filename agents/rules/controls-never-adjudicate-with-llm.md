---
title: Never put a model in a verdict's decision path
impact: CRITICAL
impactDescription: The invariant every server here depends on
tags: determinism, invariant
---

## Never put a model in a verdict's decision path

**Impact: CRITICAL**

A model may write a detector, a rule or a scoring table. It may never decide whether
something passes. Ask a model "does this code meet the ISM?" twice and you can get two
answers. A verdict that changes its mind cannot be cited to an assessor, reproduced in a
review, or tested.

Every verdict here (a finding and its level, a citation match, an APP ranking, a spelling
error, a check digit) comes from ordinary code over bundled data: same input, same output.

The MCP client is a model, and that is fine. The server gives it deterministic results and
the client reasons over them. The line is that the **server** never asks a model, whether
through an SDK, an HTTP call, or MCP sampling (`create_message`).

Detecting that the code under review uses a model is a different thing and is fine. The
`AI_USAGE` patterns in the scan detectors match imports of `openai` or `anthropic`; they
never call them.

**Incorrect (the server asks a model for the verdict):**

```python
async def review(ctx, text: str) -> dict:
    answer = await ctx.session.create_message(
        messages=[...], max_tokens=200)  # "Is this a contravention of APP 11?"
    return {"finding": answer.content.text}
```

**Correct (a fixed rule decides; the client explains):**

```python
def review(text: str) -> dict:
    hits = [d.id for d in DETECTORS if d.pattern.search(text)]
    return {"findings": hits, "basis": [KB["rules"][h]["quote"] for h in hits]}
```

Enforced by: review. Nothing mechanically rejects a model call yet. A grep for
`create_message`, `anthropic` or `openai` imports under `mcp-servers/*/src` is a quick check.

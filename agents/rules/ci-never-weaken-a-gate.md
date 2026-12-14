---
title: Never weaken a check to make CI green
impact: HIGH
impactDescription: A weakened check reports success over the gap
tags: ci, tests, integrity
---

## Never weaken a check to make CI green

**Impact: HIGH**

When a test or workflow step fails, fix the cause. Don't skip the test, loosen the
assertion, mark it `xfail`, drop a platform from the matrix, add `continue-on-error`, or
narrow what it covers so the failure goes away.

A quietly weakened check is worse than none. It still produces a green tick, and the
thing it claims to look at is no longer being looked at.

If you genuinely can't fix it, say so and leave the run red. An honest red build is a
working check.

**Incorrect:**

```yaml
- name: Unit tests
  run: uv run --no-sync python -m pytest -q
  continue-on-error: true        # Windows path test started failing
```

```python
@pytest.mark.skipif(sys.platform == "win32", reason="flaky")   # added after it went red
```

**Correct:** fix the path handling so the test passes on Windows. If a test is genuinely
platform-specific by design, say why in the skip reason, and make that decision when the
test is written, not after it fails.

Deciding in advance what a check covers is design. Changing it after it goes red is the
thing this rule forbids.

Enforced by: review.

---
title: Test every detector in both directions
impact: HIGH
impactDescription: The silent case matters more than the firing one
tags: testing, detectors
---

## Test every detector in both directions

**Impact: HIGH**

Every detector, pattern or rule that produces a finding needs a test input that makes it
fire **and** a test input it must stay silent on.

The silent case matters more. Any detector can be made to fire, and a pattern matching
everything fires perfectly. What separates a check from noise is that it stays quiet on
correct input. A detector that flags `cur.execute("SELECT 1", ())` teaches users to ignore
the server, and an ignored server reports findings while changing nothing.

Aim for at least three firing cases and one silent case per detector, kept next to each
other so a reader sees the boundary. A whole-repository "bad project" and "clean project"
pair is useful, but it doesn't replace this: it shows the set of detectors works, not that
each one does.

**Incorrect (only the firing case):**

```python
def test_injection_flagged(tmp_path):
    (tmp_path / "a.py").write_text('cur.execute(f"SELECT * FROM t WHERE id = {uid}")')
    assert "injection-sink" in detectors_hit(tmp_path)
```

**Correct:**

```python
CASES = [
    ("injection-sink", 'cur.execute(f"SELECT * FROM t WHERE id = {uid}")', True),
    ("injection-sink", 'cur.execute("SELECT * FROM t WHERE id = " + uid)', True),
    ("injection-sink", 'subprocess.run(cmd, shell=True)', True),
    ("injection-sink", 'cur.execute("SELECT * FROM t WHERE id = %s", (uid,))', False),
]

@pytest.mark.parametrize("detector,line,fires", CASES)
def test_detector_boundary(tmp_path, detector, line, fires):
    (tmp_path / "a.py").write_text(line)
    assert (detector in detectors_hit(tmp_path)) is fires
```

When you change an existing detector, run its cases before and after, and show both
directions still hold.

Enforced by: review. The scan tests in ism-requirements-au and privacy-review-au don't yet
cover every detector in both directions. Closing that gap is outstanding work, and new
detectors should arrive with their cases.

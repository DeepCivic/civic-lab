---
title: Never assert what you have not checked
impact: HIGH
impactDescription: Fluent, unverified output is the characteristic failure of AI-assisted work
tags: honesty, verification, quality
---

## Never assert what you have not checked

**Impact: HIGH**

These servers quote legislation, cite decided cases and name ISM controls. A fabricated
control ID, a misquoted section or a case that does not exist looks exactly like competent
work, and it is the error these tools exist to prevent in other people's work.

If you can't verify something, mark it unverified and say why. An admitted gap costs you
less than a wrong claim costs whoever finds it.

This applies to:

- **Citations and quotations.** Quote bundled source text verbatim from the knowledge base.
  Don't paraphrase it in quotation marks, and don't cite an identifier you haven't looked up.
- **Claims in READMEs and CHANGELOGs.** "Covers all 1,192 controls" needs a count you
  actually ran.
- **Reports back to the user.** "Tests pass" means you ran them and saw them pass, on which
  package and which platform.

**Incorrect:**

```markdown
All control IDs verified against the current ISM.
```

**Correct:**

```markdown
All 42 ISM control IDs referenced in ism-requirements-au's rules[] resolve in kb.json
(ISM 2026.09, 1,192 controls). Asserted by
tests/test_kb.py::test_every_referenced_control_exists_and_requirement_is_verbatim.
```

Enforced by: the knowledge-base tests in each server, for structural checks on quotations;
review for everything else.

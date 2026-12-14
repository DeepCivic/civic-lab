---
title: Pin exactly what decides a verdict, or record no version at all
impact: CRITICAL
impactDescription: A floating source is a non-deterministic verdict by definition
tags: pinning, determinism, provenance
---

## Pin exactly what decides a verdict, or record no version at all

**Impact: CRITICAL**

A verdict is only reproducible if what produced it is fixed. In this repository that
means:

- **Bundled data:** the exact source release it was built from, such as
  `ISM September 2026, OSCAL v2026.09.4`. Never "latest" and never "current".
- **Derived code:** the exact upstream commit or release it was ported from.
- **A tool a test or workflow runs to reach a verdict:** an exact version.

If you cannot confirm a version, **don't guess one**. Write that it is unknown. A version
nobody checked looks like diligence and is not.

**Package dependencies are different.** These servers are libraries that other people
install alongside other packages, so `pyproject.toml` uses lower bounds (`mcp>=1.22`), and an
upper bound only where a known break exists, with a comment saying what breaks. An exact pin
there would make the package uninstallable next to anything else. Where a dependency's
version changes a verdict (writing-au's `textstat` syllable counts, for example), say so in
the comment beside it.

**Incorrect:**

```text
Bundled: the current ISM.
```

```toml
dependencies = ["textstat"]   # no floor; older releases count syllables differently
```

**Correct:**

```text
Australian Government Information Security Manual (September 2026), as the OSCAL catalog
and baseline profiles v2026.09.4.
```

```toml
"textstat>=0.7.8",  # older releases need pkg_resources / differ in syllable counts
```

**Known gap:** the workflows reference GitHub Actions by major-version tag (`@v4`), which
moves. Pinning them to a full commit SHA is outstanding. Don't add new tag-only references.

Enforced by: review.

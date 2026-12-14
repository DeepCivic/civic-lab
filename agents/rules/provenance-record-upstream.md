---
title: Third-party content carries its source, version and licence
impact: CRITICAL
impactDescription: Unattributed content is a licensing defect that passes to every reuser
tags: provenance, licensing, notice
---

## Third-party content carries its source, version and licence

**Impact: CRITICAL**

The servers here bundle legislation, government publications, ISM text, dictionaries and
ported code. That is deliberate, because it makes them work offline. It also means we carry
the upstream licence for every piece we include. Each package is Apache-2.0, and we can't
relicense content we did not write.

Every package that bundles or derives third-party content has a `NOTICE` naming, for each
source:

1. What it is, and which file in the package holds it.
2. The exact release, version or commit (see
   [provenance-pin-exactly](provenance-pin-exactly.md)). A branch name is not a pin.
3. Its licence, with a link, and the attribution it requires.
4. Any non-endorsement statement the source's terms ask for.

Update `NOTICE` in the same change that adds or refreshes the content.

**Watch for share-alike licences.** CC BY-SA content puts a copyleft obligation on whatever
file receives its text. Cite and paraphrase such sources; don't copy them in.

Data that users download themselves (the ABR bulk extract, for instance) is not bundled.
`NOTICE` should say so, and say what attribution falls on anyone who redistributes output
derived from it.

**Incorrect:**

```text
Includes ISM data from ASD.
```

**Correct:**

```text
* Australian Government Information Security Manual (September 2026), as the OSCAL catalog
  and baseline profiles v2026.09.4 published by the Australian Signals Directorate
  (https://github.com/AustralianCyberSecurityCentre/ism-oscal): control statements ...
  reproduced verbatim. (c) Commonwealth of Australia, Creative Commons Attribution 4.0
  International.
```

Enforced by: review.

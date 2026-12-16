---
title: Keep diffs small and reviewable
impact: HIGH
impactDescription: Under ~500 lines and ~10 code files
tags: quality, review
---

## Keep diffs small and reviewable

**Impact: HIGH**

Large changes are hard to review, hide defects and are painful to revert. Aim for under 500
changed lines and under 10 code files, with each change doing one thing.

Generated files (`kb.json`, `phrases.json`, `dfat.json`), lock files and documentation don't count
toward the limit. A regenerated knowledge base belongs in a change of its own, so its diff
isn't mixed up with code.

Ways to split work that has grown too large:

1. **By package.** One server per change. Packages release independently, so a change
   spanning two is two releases anyway.
2. **By detector.** One detector or rule with its tests and fixtures.
3. **Refactor before feature.** Preparatory restructuring lands first, on its own.
4. **Data separately from code.** A knowledge-base refresh, then the code that uses it.

Enforced by: review.

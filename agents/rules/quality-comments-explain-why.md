---
title: Comments explain why, not what
impact: MEDIUM
tags: quality, comments
---

## Comments explain why, not what

**Impact: MEDIUM**

A comment restating the code is noise that rots. A comment recording the reasoning survives
refactoring and stops the next person reintroducing a bug someone already fixed.

The comments worth writing are the ones recording a trap someone already fell into.

**Incorrect:**

```python
# Load the knowledge base
kb = json.loads(path.read_text())
```

**Correct:**

```python
"mcp>=1.22,<2",  # 2.x renamed FastMCP; older 1.x breaks on current pydantic
```

The second is load-bearing: delete it and someone eventually "simplifies" the bound away.

Enforced by: review.

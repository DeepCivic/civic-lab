# Sections

Every section, its order and its impact level. The ID in parentheses is the filename prefix:
a rule file is named `{section}-{name}.md` using one of these IDs.

Section-registry pattern adapted from `calcom/cal.com` at `3894f37e` (MIT), by way of
DeepCivic's runwAI.

---

## 1. Controls (controls)

**Impact:** CRITICAL
**Description:** What may and may not decide a verdict. A server that lets a model decide
produces findings and citations that cannot be reproduced, which is the worst failure a
tool here can have.

## 2. Provenance (provenance)

**Impact:** CRITICAL
**Description:** Exact versions for verdict-affecting tools and data sources, and the
source and licence for every piece of third-party content. Unattributed content is a
licensing defect that passes to everyone who reuses the tool.

## 3. Code quality (quality)

**Impact:** HIGH
**Description:** Reviewable diffs, honest claims, and comments that explain intent.

## 4. Testing (testing)

**Impact:** HIGH
**Description:** Detectors tested in both directions, and documented false-positive
classes. A detector that cannot tell good input from bad is noise, and users switch off
noise.

## 5. Reporting (reporting)

**Impact:** HIGH
**Description:** What a tool's output says about what it did not do. Silence must never
read as clean.

## 6. CI/CD (ci)

**Impact:** HIGH
**Description:** Integrity of the tests and workflows. A red build is not resolved by
making the check weaker.

## 7. Reference (reference)

**Impact:** LOW
**Description:** File locations and local development setup.

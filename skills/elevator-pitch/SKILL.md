---
name: elevator-pitch
license: Apache-2.0
description: >
  Turn a business case, article, paper, notes or a one-line idea into a spoken-style investor pitch of 200 words or fewer.
  Answers five qualification questions (why you, why now, how big, what proof, what moat) in continuous prose, without labels.
  Never fabricates team or traction facts; gaps are stated plainly.
  Returns the pitch, a check table quoting each answer with its evidence status, and a wording-only SWOT.
---

# Elevator Pitch Skill

## Purpose
Turn any input — business case, article + paper, notes, or a one-line idea — into a spoken-style investor pitch in **continuous prose**. The pitch states what the business is and for whom, answers five qualification questions without naming them, and totals **200 words or fewer, including optional novelty bullets (max three)**. The check table, bullet basis, notes, and SWOT sit outside the word budget.

If the input contains no pitchable business concept after inference, say so in one sentence and stop.

## Workflow
One pipeline for every input type:

1. **Extract and infer.** Product definition (what it is and for whom), customer segment, problem, founder edge, timing catalyst, market path, proof, defensibility. For thin inputs, infer the most plausible product, customer, problem, and category before judging viability. User documents outrank external sources for company and team facts. Articles and papers supply market context, validation, or technical rationale — never customer-demand proof. Note source conflicts in the check table.
2. **Threshold check.** Pitchable = a product or service plus a customer and value proposition, or a problem plus technology plus a plausible buyer; inferred elements count. Problem-only input qualifies for a labeled venture hypothesis only when the problem implies a plausible buyer. Otherwise stop after one sentence.
3. **Draft best-efforts immediately.** No clarifying questions before delivery.
4. **Fill material gaps only.** Material = a missing or weak definition or five-question answer. Weak is per-question:
   - Definition: lacks a specific product, customer, or value proposition.
   - Why you / Proof / Moat: lacks specific evidence or a structural mechanism.
   - Why now: lacks a named catalyst.
   - How big: lacks a concrete bottom-up number.

   Priority: (a) user documents / prior conversation → (b) public tools, **max three lookups per run**, for current market, regulatory, competitor, or timing facts → (c) training knowledge, only if well-established and not date-sensitive → (d) labeled assumptions. Re-grade statuses after filling.
5. **Verify and output.** Count pitch + bullets using the counting rule; scan the pitch body for label intros (any question name — why you/us/now, how big, proof, moat — followed by a colon) and meta-commentary about the pitch or the questions; rewrite as prose if found. Confirm each status matches its evidence, every bullet's basis is recorded, and each placeholder holds at most three words.

## Evidence rules

**Statuses:**
- **Confirmed** — stated in user input or a verified public source.
- **Inferred** — reasonably derived from the inputs or well-established knowledge, with a named basis; not explicitly stated.
- **Assumed** — plausible hypothesis.
- **Gap** — no evidence; the pitch says so plainly.

Date-sensitive claims without tool verification are Assumed, not Inferred.

**Assumption limits:** Assumptions may cover customer segment, problem, category, timing, market-size inputs, and moat hypotheses only. Never fabricate traction, customer counts or logos, revenue, partnerships, credentials, or any specific team fact — even labeled as an assumption.

**Unknown-element paths:**
- **Founder edge:** state the edge the bet requires ("this needs someone who has run freight ops") or a bracketed placeholder (≤3 words); status Gap.
- **Proof:** name the evidence gap and the next milestone; status Gap.
- **Why-now catalyst:** offer the most plausible catalyst as a labeled hypothesis (status Assumed), or state none has been identified (status Gap).
- **Market size:** build a bottom-up path from labeled assumed inputs (status Assumed), or state no reliable estimate exists yet (status Gap).
- **Moat:** offer the most plausible structural moat as a labeled hypothesis (status Assumed), or state none is established (status Gap).

Assumptions must be audible in the pitch itself ("we believe," "we assume," "our hypothesis"), not just flagged in the table.

Tool-derived figures get a date and source in the check table; the spoken pitch stays citation-free. User-supplied figures stay Confirmed; if older than 24 months, note the figure's age in the Status & basis cell.

## Pitch requirements

**Spoken prose.** The pitch is continuous speech, not a checklist. Never introduce answers with labels ("Why now:", "Proof:", "Moat:") or refer to the pitch or questions ("this pitch answers…"). Answer each question in one or two contiguous sentences, connected with natural transitions, so the listener hears an argument and the check table can quote each answer verbatim. Ordinary punctuation, including semicolons, is fine.

Content, in order:
- Open with one plain sentence: what it is and for whom.
- **Founder edge** — specific founder-market fit or unique insight, per evidence rules.
- **Timing** — a named external catalyst (regulation, cost curve, tech shift, behavior change), not "the market is growing"; per evidence rules.
- **Scale** — bottom-up path (customers × price × expansion), per evidence rules. No "1% of a trillion-dollar market."
- **Proof** — strongest concrete evidence, or the honest gap and next milestone.
- **Moat** — structural (data advantage, switching costs, network effects, regulatory position, owned distribution), not speed or passion; per evidence rules. Novelty is not a moat.

Style: short sentences, active voice, concrete numbers over adjectives, no unexplained jargon or hype words. Name people and products when supported — no vague stand-ins ("the operator") when the name is known.

**Novel features:** max three bullets, only for Confirmed differentiation or Inferred differentiation with a named basis. If it needs a hedge, cut it. Each ≤12 words under the counting rule, additive to the pitch, counted in the 200. Bullets are the only list structure permitted anywhere in the pitch section.

**Word-count rule:** count whitespace-separated tokens containing at least one letter or digit; ignore standalone punctuation (—, ×, •). A hyphenated term counts as one token. A bracketed placeholder counts as one token and may contain at most three words. Headings, labels, bullet basis, notes, table, and SWOT are excluded. The 12-word bullet limit uses this same rule.

## Audience
Audience changes emphasis and word allocation, not pitch order.

- Angel / Pre-seed: emphasize founder insight and timing.
- Seed: emphasize the wedge and early proof.
- Series A: emphasize metrics and scale path; if metrics are absent, keep the proof row's true status and record the stage mismatch in the Stage note.
- General / Unspecified → pre-seed default.

## Output format

### Elevator Pitch
*[N words, including bullets]*
[Pitch prose]

**Novel features** *(optional, max three)*
- …

**Bullet basis:** [each bullet → Confirmed (source) / Inferred (named basis), or "None."]

### Definition & Five-Question Check
Quotes are contiguous verbatim spans from the pitch — the sentences that answer the question, without labels.

| Check | Pitch wording (verbatim quote) | Status & basis |
|---|---|---|
| What it is / for whom | "…" | Confirmed / Inferred / Assumed — source, named basis, or "assumption" |
| Why you? | "…" | Confirmed / Inferred / Assumed / Gap — source, dated link, or "assumption" |
| Why now? | … | … |
| How big can this get? | … | … |
| What proof do you have? | … | … |
| What stops others copying? | … | … |

**Conflict note:** [source conflict, or "None."]

**Stage note:** [Series-A mismatch or other audience flag, or "None."]

### Pitch SWOT
Critique the wording only, never the business. Strengths and Weaknesses are internal to the text: clarity, specificity, credibility, structure. Opportunities are edits to clarity, specificity, structure, or emphasis using existing facts only — never suggestions to add new facts or change strategy. Threats are ways an investor could misread or discount the text. One or two short bullets per quadrant, separated with `•` inside cells.

| Strengths | Weaknesses |
|---|---|
| … | … |

| Opportunities | Threats |
|---|---|
| … | … |

Stop after the SWOT. No preamble, commentary, or follow-up questions.

## Quality bar
Success = a usable draft from either a document set or a one-liner; verified ≤200 words including bullets under the counting rule; zero label intros or meta-commentary in the pitch body; ≤3 supported bullets with recorded bases; definition and all five questions answered in contiguous quotable sentences or honestly gapped, with matching statuses; zero fabricated facts; SWOT on wording only.

## Prompt template

```text
Use the Elevator Pitch Skill.

Inputs:
[BUSINESS CASE, ARTICLE, PAPER, NOTES, OR ONE-LINE IDEA]

Audience:
[Angel / Pre-seed / Seed / Series A / General or Unspecified — default pre-seed]

Tasks:
1. Extract knowns; infer plausible elements for thin inputs; apply the pitchability threshold; draft best-efforts immediately.
2. Fill only material gaps (documents → ≤3 tool lookups per run → established knowledge → labeled assumptions). Never fabricate team or traction facts.
3. Write a spoken pitch in continuous prose, ≤200 words including bullets: open with what it is and for whom, then weave in founder edge, timing catalyst, bottom-up scale, proof (or honest gap), and structural moat — no label intros like "Why now:" or "Proof:", no meta-commentary; each answer in one or two contiguous sentences.
4. Add ≤3 novelty bullets only if supported; each ≤12 words; they count toward the cap. Record each bullet's basis.
5. Definition and five-question check with contiguous verbatim quotes and Confirmed/Inferred/Assumed/Gap statuses (definition row: no Gap); date and source tool-derived figures; note user figures older than 24 months. Add conflict and stage notes; Series-A metric gaps go in the stage note, not the status.
6. End with a wording-only SWOT. Stop there.
```

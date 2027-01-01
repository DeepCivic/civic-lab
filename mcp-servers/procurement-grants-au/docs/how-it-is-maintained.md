# How procurement-grants-au is maintained

This server helps people outside government find out how the Australian Government buys things and gives grants. It answers with the rules' own words. This page explains how those words are prepared, who decides what, and what the
process can't promise.

**In short:** every passage is copied from a published source, and software checks it still matches. AI drafted the common questions and chose the passages that answer them, and a person reviewed every pair. A person approves every
update. The server itself uses no AI and never goes online.

## From publisher to your assistant

| Step | What happens | Who or what decides |
| --- | --- | --- |
| 1. Watch | Each month, the legislation and 18 Department of Finance pages are checked for changes: 17 from five guides (RMG 400, 411, 416, 417 and 423), and the Procurement Policy Note on supplier payment terms. The Federal Register of Legislation is searched for new issues of the procurement and grants rules | Software |
| 2. Collect | Changed documents are added beside the earlier copies, so any past version can be traced | Software |
| 3. Prepare | Documents are split into short passages that keep their citation, such as `CPR 9.7`. AI models help here (see below) | Software |
| 4. Label | Each passage is labelled: who it is for, what stage it applies to, whether it is a "must" or a "should" | Fixed rules |
| 5. Draft | Common questions are written in plain words and matched to the passages that answer them. Thresholds and time limits are recorded with the passage that states each one. Passages are grouped into sets for the guided tools | AI tools, working for DeepCivic |
| 6. Review | Every question-and-answer pair is read and accepted before it can be included | A person |
| 7. Build and check | Every passage is matched to its source, every change since the last version has to be explained, and the server's tests run | Software |
| 8. Approve | A maintainer reviews the update, accepts it, and publishes a release | A person |

The result is one read-only file inside the package.

## Where AI is used, and where it isn't

**Preparing documents.** AI models mark up the structure of each document: its headings, defined terms, cross-references, and clutter such as page numbers. Fixed rules use that mark-up to label passages and leave the clutter out. A mistake there could mislabel a passage or leave one out, but not change its words.

**Drafting.** AI tools drafted the questions, chose the passages that answer them, recorded the thresholds and time limits, and grouped the passages each guided tool shows. They also help write the software. Software checks that each threshold and time limit appears in the passage it is quoted from.

**When you ask a question, the server uses no AI.** It doesn't write or summarise an answer. It returns quoted passages, and the same question gets the same passages. Fixed rules work out dates and thresholds.

## What stops an update

An update stops if:

- a passage doesn't match its source;
- a passage has changed, appeared or disappeared and the reason isn't known;
- a threshold or time limit isn't stated in a passage the server includes;
- a question-and-answer pair hasn't been reviewed, or its answer has changed since the review;
- a source has no confirmed licence;
- any of the server's tests fails.

The update waits until the cause is fixed. Your version keeps working.

## What this can't promise

- **Immediate updates.** We check for changes monthly. A change reaches you after we review and release it, and you update the package.
- **Legal advice or a verdict.** The server is not designed to provide interpretation. Even the question and answer content is derivative of published sources.

## Check it yourself

- Ask your assistant for `dataset_status` to see every source, its version and the date it was retrieved.
- [PROVENANCE.md](../PROVENANCE.md) lists sources and licences, what is left out, and how to check any passage.

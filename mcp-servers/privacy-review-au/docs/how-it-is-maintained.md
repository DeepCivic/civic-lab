# How privacy-review-au is maintained

This server reviews a project against the Australian Privacy Principles and compares what it finds with decided cases.
This page explains how the law and cases behind it are prepared, who decides what, and what the process can't promise.

**In short:** the law and decisions come from published sources. DeepCivic writes the rules from them, with help from AI
tools. Software finds every quotation in its source, and a person approves every update. The server itself uses no AI.

## Process

| Step | What happens | Who or what decides |
| --- | --- | --- |
| 1. Watch | Each month, the legislation, the privacy regulator's determinations and the case-law collection are checked for changes, including Acts whose current version is about to be replaced | Software |
| 2. Collect | Changed documents are added beside the earlier copies, so any past version can be traced | Software |
| 3. Prepare | Documents are turned into text with their paragraph numbers kept. AI models help here (see below) | Software |
| 4. Read and write | The rules, the patterns drawn from decided cases, and the quotations that support them are written or revised from the legislation and decisions | DeepCivic, with AI tools helping to draft |
| 5. Build | Every quotation is found in its source and its position recorded | Software |
| 6. Check | The new version is compared with the current one, and the server's tests run against it | Software |
| 7. Approve | A maintainer reviews the update, accepts it, and publishes a release | A person |

The result is one read-only file inside the package. Reviews work offline, except for a live website check that runs
only if you turn it on.

## Where AI is used, and where it isn't

AI models help with the research. They pick out which laws and cases each decision cites, and suggest related decisions
worth reading. These are leads, not findings. [NOTICE](../NOTICE) names those tools.

AI tools also help DeepCivic write the software and draft the rules. A maintainer approves each release, but that is not
a line-by-line check of every rule by a lawyer.

When you run a review, AI does not decide what is found or how serious it is. Fixed rules do that, so reviewing the same
project with the same settings gives the same result.

## What stops an update

An update stops if:

- a quotation is not found in its source;
- a source has no licence recorded;
- the number of rules, sources or other entries falls sharply, which usually means something was missed;
- any of the server's tests fails.

The update waits until the cause is fixed. Your version keeps working.

A paragraph reference that doesn't match where its quotation sits is reported for checking but doesn't stop the update.

## What this can't promise

- **Immediate updates.** We check the law and the regulator's determinations monthly. A change reaches you after we
  review and release it, and you update the package.
- **Legal advice.** The rules and ratings are DeepCivic's judgement, drawn from published law and decisions.

## Check it yourself

- Ask your assistant for `kb_status` to see when the information was built and every source.
- [PROVENANCE.md](../PROVENANCE.md) lists sources, versions and licences, and shows how to check any quotation.
- [sources-and-limits.md](sources-and-limits.md) says what is not covered.

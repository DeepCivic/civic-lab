# How ism-requirements-au is maintained

This server tells a project team which Information Security Manual (ISM) controls apply to their system and what
evidence they will need. This page explains how that information is prepared, who decides what, and what the process
can't promise.

**In short:** the control text comes from the publisher and software checks it against the original. DeepCivic writes
the guidance around it, with help from AI tools. A person approves every update. The server itself uses no AI and never
goes online.

## From publisher to your assistant

| Step | What happens | Who or what decides |
| --- | --- | --- |
| 1. Watch | Each week, the ISM data, the Essentials for enterprise IT and their assessment evidence guide, and the Protective Security Policy Framework (PSPF) library are checked for changes | Software |
| 2. Collect | New releases are downloaded from the publisher. Earlier copies are kept, so any past version can be traced | Software |
| 3. Prepare | Documents are turned into text that can be searched and quoted. AI models help here (see below) | Software |
| 4. Write | DeepCivic writes the rules: what not meeting a control looks like in a code repository, and how to fix it | DeepCivic, with AI tools helping to draft |
| 5. Build | Control text is copied from the Australian Signals Directorate's (ASD's) own data file, and every quotation is matched to its source | Software |
| 6. Check | The new version is compared with the current one, and the server's tests run against it | Software |
| 7. Approve | A maintainer reviews the update, accepts it, and publishes a release | A person |

The result is one read-only file inside the package.

## Where AI is used, and where it isn't

AI models help organise the source documents and search them by meaning. That search, followed by fixed rules, picks the
short guidance quotations shown beside some rules. No one has curated those quotations one by one, so treat them as
pointers to the source.

AI tools also help DeepCivic write the software and draft the rules. A maintainer approves each release, but that is not
a line-by-line check of every rule by an ISM assessor.

AI does not supply or reword any control text. When you use the server, AI does not decide which controls apply, or
whether your project meets them. Those answers come from ASD's published data and fixed rules, so the same question gets
the same answer.

## What stops an update

An update stops if:

- a rule refers to a control that ASD has withdrawn;
- a quotation is not found word for word in its source;
- the controls listed for a security classification don't match ASD's own list;
- the number of controls, rules or other entries falls sharply, which usually means something was missed;
- any of the server's tests fails.

The update waits until the cause is fixed. Your version keeps working.

## What this can't promise

- **Immediate updates.** We check for a new ISM weekly. It reaches you after we review and release it, and you update
  the package.
- **An assessment.** The rules are DeepCivic's judgement. Only an assessor can set an assessment outcome.

## Check it yourself

- Ask your assistant for `kb_status` to see the ISM release you have and every source.
- [PROVENANCE.md](../PROVENANCE.md) lists sources, versions, licences and known gaps.
- [rules.md](rules.md) lists every rule.

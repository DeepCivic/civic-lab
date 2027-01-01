# How sanctions-au is maintained

This server screens names against Australia's sanctions list. This page explains how the list gets into the server, who
decides what, and how to keep your copy current.

**In short:** the package includes every listing on the Consolidated List from the Department of Foreign Affairs and
Trade (DFAT), as at the day it was downloaded. Software converts the list, without AI. **Refresh the list yourself
between releases.**

## From DFAT to your assistant

| Step | What happens | Who or what decides |
| --- | --- | --- |
| 1. Watch | Each week, DFAT's published spreadsheet is compared with the copy in the package | Software |
| 2. Collect | If it has changed, the new spreadsheet is downloaded from DFAT | Software |
| 3. Build | Each listing becomes one record, with every alias grouped under its main name. No listing or name is added or left out. An alias keeps any details of its own, such as a different birth date | Software |
| 4. Check | Listings added, removed and changed are set out for the reviewer, and the server's tests run on the new list | Software |
| 5. Approve | A maintainer reviews the update, accepts it, and publishes a release | A person |

## Where AI is used, and where it isn't

AI does not read, change or add to the list. It does not decide what counts as a match. Fixed rules do that, so the same
search of the same list gives the same result. AI tools help DeepCivic write the software, and a maintainer approves
each release.

## Keeping your copy current

There are two ways a newer list reaches you:

- **Update the package**, which brings the list included in that release.
- **Run a refresh**, which downloads the latest list from DFAT.

The server uses whichever copy was confirmed with DFAT more recently. By default it warns you once that copy is more
than 7 days old. Because releases are not weekly, organisations that screen regularly should schedule a refresh.

## The other sources

- **Sanctioned sponsors.** The Australian Border Force register is not included, because it names individuals and its
  reuse terms have not been checked. You download it with a refresh. We check each week that it can still be read.
- **Company identifiers.** Lookups of Legal Entity Identifiers are optional and off by default. Turning them on sends
  what you ask about to the Global Legal Entity Identifier Foundation (GLEIF).

Screening itself never sends a name anywhere.

## What stops an update

An update to the included list stops if:

- DFAT's site refuses the download;
- the spreadsheet's layout has changed, or a row can't be understood;
- the number of listings falls by more than a fifth, which is more likely a broken file than a real change;
- any of the server's tests fails.

The update waits until the cause is fixed. The server also checks its copy each time it loads, and won't screen against
a damaged one.

## What this can't promise

- **Immediate updates.** We check DFAT's list weekly, but the included copy is as recent as the release you installed.
  Refresh before you rely on it.
- **A clearance.** The server returns possible matches with reasons. "No match" does not clear anyone, and a person
  should decide what a possible match means.

## Check it yourself

- Ask your assistant for `dataset_status` to see which copy is in use, when it was retrieved and how many listings it
  has. Every screening result also names the version used.
- [NOTICE](../NOTICE) gives the source, licence and attribution.
- The [README](../README.md) explains how to refresh and how matching works.

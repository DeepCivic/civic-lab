# How abr-au is maintained

This server checks Australian Business Numbers (ABNs) and looks up businesses on the Australian Business Register. **The
package contains no register data.** This page explains where its answers come from, how we keep it working, and what is
left to you.

**In short:** answers come from the official register, either live or from a copy you download yourself. The server
itself uses no AI, and DeepCivic never sees your lookups.

## Where an answer comes from

| Option | How it works | How current it is | What you need |
| --- | --- | --- | --- |
| Number check | Tests whether an ABN or company number (ACN) is validly formed, using the published check-digit rules | Doesn't use register data | Nothing |
| Live lookup | Asks the register's web service | Current when you ask | A free access key from the register |
| Your own copy | Searches a copy of the register's public weekly extract, built on your computer | As recent as your last download | A download of about 1 GB, and disk space |

A valid number is not proof that a business exists or is active. Only a lookup can tell you that.

A live lookup sends the number or name you ask about to the register. The number check sends nothing.

**If you have both your own copy and an access key,** the server looks in your copy first. If it finds nothing, it
normally asks the live register, which sends the number or name there. To send nothing, use your own copy without an
access key.

## If you build your own copy

You choose how much of the register to keep, such as active businesses in one state. The server then:

1. downloads the official extract from data.gov.au;
2. checks that every file is present and holds the number of records it states;
3. replaces your old copy only when every check has passed.

If you keep only part of the register, a number that isn't in your copy is reported as outside it, never as
unregistered.

## Where AI is used, and where it isn't

AI does not supply, change or interpret register data. Fixed rules find answers in the register's records. AI tools help
DeepCivic write the software, and a maintainer approves each release.

## What we maintain

| Step | What happens | Who or what decides |
| --- | --- | --- |
| 1. Watch | Each month, the public extract's files and published format are compared with what the server expects | Software |
| 2. Fix | If the format has changed, the server is updated to match and its tests are run | DeepCivic, with AI tools helping to write the code |
| 3. Approve | A maintainer publishes a release | A person |

We check the format, not the contents. Keeping your copy current is up to you.

## What this can't promise

- **Immediate updates.** We check the register's format monthly. Your own copy is as recent as your last download, and
  answers from it show the extract's date.
- **That the register is right.** The server reports what the register holds. It doesn't interpret or correct it.

## Check it yourself

- Ask your assistant for `register_status` to see which source is in use, the date of your copy and how complete it is.
- [NOTICE](../NOTICE) gives the register's licence and attribution.
- The [README](../README.md) covers access keys, building a copy and the register's terms of use.

# How writing-au is maintained

This server checks Australian spelling, grammar and reading level. This page explains where its word and phrase lists
come from, who decides what, and what the process can't promise.

**In short:** the checks use open-source language data, short lists added by DeepCivic, and fixed rules. The server
itself uses no AI. It never goes online, so it doesn't send your text to any outside service.

## What the server relies on

| Check | What it uses | How it is kept current |
| --- | --- | --- |
| Spelling | Two releases of an Australian English dictionary, a short list of Australian words and names they lack, and a list of American spellings with the Australian ones | The dictionary is checked monthly for a new release. A person decides whether to adopt it. The other two lists change only when DeepCivic changes them |
| Grammar | A list of commonly mistaken phrases from Harper, an open-source grammar checker, a few added by DeepCivic, and fixed rules for things like repeated words | Checked monthly. A changed phrase list is rebuilt by software, then reviewed by a person |
| Reading level | A published readability formula (Flesch-Kincaid), and a pronouncing dictionary used to count syllables | Fixed. Changes only if a person decides to change it |

New phrases add a few corrections that are easy to review. A new dictionary can change the result for thousands of
words, so a person weighs it up first.

## Where AI is used, and where it isn't

When you check your writing, the server uses no AI. Fixed rules do the checking, so the same text gets the same result.

AI tools help DeepCivic write the software. They also helped draft the short list of Australian words and names and the
few phrases DeepCivic added, and helped correct the list of American spellings. A maintainer approves each release.

## How a phrase update reaches you

| Step | What happens | Who or what decides |
| --- | --- | --- |
| 1. Watch | Each month, Harper's phrase list is compared with the copy in the package | Software |
| 2. Rebuild | If it has changed, the list is rebuilt from Harper's published version, which is recorded | Software |
| 3. Check | The server's tests run on the new list. They cover mistakes it must catch and correct writing it must leave alone | Software |
| 4. Approve | A maintainer reviews the update, accepts it, and publishes a release. A phrase that is sometimes correct can be left out | A person |

## What stops an update

An update stops if:

- the list shrinks by more than a fifth, which usually means something was missed;
- any of the server's tests fails.

The update waits until the cause is fixed. Your version keeps working.

## What this can't promise

- **Immediate updates.** We check the phrase list and the dictionary monthly. A change reaches you after we review and
  release it, and you update the package.
- **An editor's judgement.** The server looks for known words, phrases and patterns. It does not understand a sentence,
  so it misses some errors and flags some correct words. Use it to support an editor, not to replace one.

## Check it yourself

- [CHANGELOG.md](../CHANGELOG.md) says what changed in each release, including what is now flagged or no longer flagged.
- [NOTICE](../NOTICE) gives the source, version and licence of each outside list.
- The [README](../README.md) explains what each check does and doesn't look for.

# Changelog

## 0.1.3 (unreleased)

- **Every tool has a title and says what it does to your data**, so a client can tell which tools only read. All three only read.
- **One request can't stop a hosted server for everyone.** The suggestions for each misspelled word take about 0.1 seconds, and
  nobody else was answered meanwhile, so 2 KB of made-up words, or a long list of names, held up every other user for 20 seconds.
  Checks now run in threads. Over HTTP only, a text can have up to 50,000 characters, the first 50 different misspelled words get
  suggestions, and the first 1,000 issues are listed. The answer says when it reached a limit, and `issue_count` counts every issue.
- **Long unbroken runs of letters, dots or spaces are fast.** 20 KB of them could take 10 seconds or more.
- What is flagged is the same, except that an address or file name is no longer recognised as one when a part of it is longer than
  any real one: 255 characters for a file name or the part before an @, 63 for a part of a domain.
- A shorter description in the registry listing.

## 0.1.2 (2027-01-01)

- **Far fewer correct words are flagged as misspellings.** On 293,000 words sampled at random from Australian court decisions and
  legislation, flagged words fell from 7,672 to 4,374, and most of those left are names of people. On 345,000 words of government
  guidance and legislation, some of which the new word list was drawn from, they fell from 8,154 to 960.
  - A word is right if either of two en_AU releases has it. The February 2026 release is added beside the December 2020 one.
    It brings about 1,000 newer words, such as "lockdown" and "endnote". It doesn't replace the older one because it drops
    about 200, including "among", "enquiry" and "percent".
  - A new list, `australian_words.txt`, holds words both lack, such as "wellbeing", "onboarding", "Centrelink", "Parramatta"
    and "Gadigal".
  - Abbreviations ("GST", "SMEs"), names with a capital inside ("AusTender"), web and email addresses and file names are
    skipped, and "pre-approved" is right because "approved" is. The cost is that a short misspelling in capitals, such as
    "TEH", is caught only in a line that is all capitals.
- **More American spellings are named as such**, with the Australian one suggested: "customizable", "strategize",
  "sanitization" and others were only called misspellings.
- **Suggestions include the new list's words**, so "welbeing" suggests "wellbeing".
- **More wrong phrases are caught.** 26 of Harper's were skipped because of how its source lays them out, such as "holy grale"
  and "rose the question"; `phrases.json` now has 597, from Harper at commit `3465f30403d03c0a9d03c0e9182ba64edeae654d`.
  Seven common ones it lacks are added: "all intensive purposes", "a case and point", "one in the same", "deep-seeded", "tow the
  line", "peaked my interest" and "baited breath". Three of Harper's are not used, because each has a
  correct use: "now a day" ("it is now a day late"), and "arose the question" and "arisen the question" ("then arose the question
  whether").
- **Long documents are faster.** Suggestions for a word are worked out once, not each time it appears. A run of more than
  40 letters gets none. A word with more than eight hyphens, which could make the check hang, is now checked part by part.

## 0.1.1 (2027-01-01)

- **Correct Australian words are no longer called American.** `check`, `draft` and `curb` are never flagged. `license`,
  `practice`, `meter` and `tire` are flagged only where the words before them show the American use: "a license" is
  flagged, "to license" is not. `prize` is no longer "corrected" to `prise`, and `Labor` and `Gray` with a capital are
  taken as names. The cost is that some American uses now go unflagged, such as "a bank check" or "a draft of air".
- **`a`/`an` is right for more words.** "A unanimous vote", "an MOU", "an FOI request", "an SES officer" and similar were
  flagged, and the wrong forms were not. `FAQ` takes either.
- **Addresses, file names and abbreviations are not punctuation errors.** `www.abs.gov.au`, email addresses, `file.txt`,
  `section 4.a`, `e.g.` and `9 a.m.` no longer ask for a space or a capital letter.
- **The reading level never uses the network.** On first use textstat didn't recognise the bundled dictionary, and
  downloaded another copy into `~/nltk_data`. That copy, or any other one on NLTK's search path, was then used in place
  of the bundled one, so a result could depend on the machine. Only the bundled dictionary is used now.
- **HTTP mode answers under a real hostname.** Bound to anything other than loopback, including the default `0.0.0.0`,
  it answered 421 to any client whose Host header was not localhost. With `HOST=127.0.0.1` that check stays on.
- **147 more phrase corrections**, taking `check_grammar` from 424 to 571, such as "bain of my existence", "hi-jacked" and
  "the worse thing". None is removed or changed. They come from Harper at commit
  `9ddf6b5b6d3306399bec26c6e2e4beedb6563998`, which `phrases.json` now records, and `data/manifest.json` is new.
- Published to PyPI as `writing-au`, as well as the Docker image, so an MCP client can run it with `uvx` and no Docker.
- `server.json` description reworded to use the words people search for. No change to what the server does.

## 0.1.0 (2026-12-17)

First release.

- Three deterministic, offline checks: `check_spelling` (the en_AU Hunspell dictionary, with Americanisms labelled),
  `check_grammar` (424 phrase corrections and `a`/`an` detection from Harper, plus mechanical rules) and
  `get_reading_level` (Flesch-Kincaid grade mapped to an Australian school year).
- Everything the checks read ships in the package, including the CMU Pronouncing Dictionary that textstat would
  otherwise download on first use, so the server runs air-gapped.
- Docker image `ghcr.io/deepcivic/writing-au` for linux/amd64 and linux/arm64, stdio by default. `--http` or
  `MCP_TRANSPORT=http` serves stateless streamable-HTTP on `/mcp`; build with `--build-arg MCP_TRANSPORT=http` for a
  host such as AWS Bedrock AgentCore Runtime that cannot pass either.

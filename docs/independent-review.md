# Independent review: a blind test, what it found, and what changed

The answer key in `eval/answer_key.yaml` was written by the same person who wrote the rules, so a perfect score on
it shows the rules do what was intended, not that the intent is complete. To test the intent, a separate reviewer
wrote a second set of vendors and an answer key without seeing the code.

## How the blind set was made

- **Who wrote it:** a separate AI reviewer (a fresh Claude session) that was given only [CHECKS.md](../CHECKS.md),
  [docs/snapshot-format.md](snapshot-format.md), `owners.yaml` and the format of one example capture. It never saw
  the code, the scenario generator or the first answer key. It was asked to write cases that would break a tool that
  follows CHECKS.md literally.
- **What it wrote:** 10 new fictional vendors, 56 captures over 2027, **38 planted AI changes** and **14 harmless
  changes**, with its expected severity and routing for each, case notes and the readings it chose wherever CHECKS.md
  was ambiguous. All of it is in [eval/blind/](../eval/blind/), unchanged.
- **The first run** used the code as it stood, before anyone looked at the cases. Its report is saved as
  [eval/blind/first-run.md](../eval/blind/first-run.md) and is not edited.

## First run, before any change

| Measure | Result |
|---|---|
| Planted AI changes caught | **27 of 38** |
| With the expected severity | 25 of 38 |
| Routed to the expected people | 24 of 38 |
| Raised on harmless changes by mistake | **7 of 14** |

## Every miss and false alarm, its cause and the fix

| Cause | First-run result it explains | Fix |
|---|---|---|
| **(a) Provider names compared letter for letter.** "Cohere Inc.", "Aleph Alpha GmbH" and "Deepgram, Inc." did not match the known-provider list, and a feature naming "Cohere" did not match "Cohere Inc." on the subprocessor list | Missed: V-02 03-08 AIW-01, V-03 05-10 AIW-01 and AIW-07, V-07 03-22 AIW-01. Wrong: V-02 04-12 AIW-08 raised as an undisclosed provider (high, Procurement) instead of a listed one (medium) | Names are compared without case, punctuation or a trailing legal suffix (Inc., GmbH, Ltd and others in `policy.yaml`). The known-provider list now includes widely used model and speech providers. "OpenAir Events Ltd" and "Gemini Print & Mail" still do not match |
| **(b) AI described in other words.** "automatic voice-to-text and condensed call digests" and "predictive scoring using neural networks" used none of the listed words | Missed: V-01 02-08 AIW-01, V-10 03-01 AIW-01 and AIW-07, and V-01 08-30 AIW-06 (the carve-out of a provider the tool had not recognised as AI) | Wider purpose vocabulary in `policy.yaml`: voice-to-text, neural, deep learning, computer vision, natural language, predictive scoring or analytics, embeddings, chatbot, copilot |
| **(c) A notice cut short later.** An existing AI subprocessor's effective date moved forward in a later capture | Missed: V-05 05-10 AIW-07 | The watch remembers when it first saw each AI subprocessor and re-tests the notice period whenever the effective date moves earlier |
| **(d) An existing subprocessor becoming an AI provider.** Database support re-described as "generative AI claim search" under the same name | Missed: V-10 05-17 AIW-01 | A subprocessor whose purpose newly describes AI is treated as a new AI provider, with its notice measured from that capture |
| **(e) Assurance checked only on the latest capture.** A report that went stale and was renewed months later disappeared from view once renewed | Missed: V-07 06-30 AIW-06 | Stale reports are found over the whole history; each report can lapse once, on the day after it turns 455 days old, unless a newer one was captured by then |
| **(f) Locations compared letter for letter.** "USA" was not "United States", and "Ireland" was not seen as inside an allowed "European Union" | False alarms: V-04 07-19 AIW-05, V-06 06-21 AIW-05 | Location aliases and groups in `policy.yaml`. The United Kingdom is not in the European Union group, and the reviewer's UK case is still raised |
| **(g) The wording rule's word list.** Bare "models" and "training" matched "pricing models" and "secure-coding training"; "content you share" and "large-scale language system" were not recognised; an "improve our models" sentence next to a training change, a plain "we no longer use AI models" next to a retired feature, and "machine learning triage" next to a switched-off "Claim triage" were raised as unexplained | False alarms: V-02 11-08, V-05 08-09, V-04 03-15, V-03 08-16, V-10 07-26 (all AIW-09). Wrong: V-04 09-20 AIW-09 low instead of medium | "Models" and "training" count only in an AI sense. More customer-data phrases. A training change explains "improve" as well as "train". A sentence that is not about training on your data is also explained by a short form of a changed feature's name, or, when the capture reduced AI use, by plainly saying AI use stopped with no "unless" or "except". **A sentence about training on your data is never explained by an unrelated change**, which the reviewer's V-09 04-26 case tests |

Each fix has its own tests in [tests/test_review_fixes.py](../tests/test_review_fixes.py), written against this
repository's own vendors with new names and sentences, so they test the behaviour and not the reviewer's exact cases.

## Where CHECKS.md was ambiguous

The reviewer recorded 13 readings it had to choose (A1 to A13 in [eval/blind/notes.md](../eval/blind/notes.md)).
Twelve now match the tool. One does not, by choice:

- **A1, who is consulted on assurance changes.** The reviewer read the old wording as "the third-party risk lead is
  involved only when a co-signature is needed", so it expected no one consulted on a medium or low AIW-06. The tool
  names the third-party risk lead on every assurance change and requires a co-signature only at high severity.
  That is the intended behaviour: the person who owns vendor assurance should hear that a report lapsed even when the
  business owner can decide alone. **The answer key was not changed.** CHECKS.md now says plainly that consulting and
  co-signing differ, and the two cases that depend on this (V-01 08-30 and V-08 09-29) are reported as routing
  differences below.

## After the fixes

| Measure | First run | After the fixes |
|---|---|---|
| Planted AI changes caught | 27 of 38 | **38 of 38** |
| With the expected severity | 25 of 38 | **38 of 38** |
| Routed to the expected people | 24 of 38 | **36 of 38** (the two are reading A1) |
| Raised on harmless changes by mistake | 7 of 14 | **0 of 14** |
| Original answer key | 40 of 40 | 40 of 40, still 0 false alarms |
| Weekly self-test | 149 of 149 | 149 of 149 |

Full report: [eval/blind/results.md](../eval/blind/results.md).

## What this does and does not show

- **The re-run is no longer blind.** The fixes were written after reading the reviewer's cases, so 38 of 38 shows
  that the fixes work on those cases, not that they generalise. The first-run number, 27 of 38, is the honest measure
  of how the tool did on cases it had not seen.
- **The fixes are general rules, not exceptions for named cases.** No vendor name or date from the blind set appears
  in the code or in `policy.yaml`, except well-known real provider names on the known-provider list.
- **Keyword lists remain a limitation.** A vendor can describe AI in words no list contains. AIW-09 is the safety net
  for that: any new sentence that mentions AI and is not explained goes to a person.
- **The short-name explanation is a trade-off.** A plain AI sentence that shares a word with a changed feature's name
  is treated as explained. This can hide a low-priority wording read; it can never hide a sentence about training on
  your data.
- **The next step is a second, fresh blind set** from a reviewer who has not seen these fixes.

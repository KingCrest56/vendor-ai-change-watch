# Rule catalogue

Nine rules compare a vendor's latest capture with the one before it. Rules alone set the severity,
the due date and who decides. The optional AI note never does.

## How severity starts: the vendor's exposure

| Exposure | When |
|---|---|
| High | Tier 1 vendor holding sensitive data (client or employee personal data, health data, or confidential data) |
| Medium | Tier 2 vendor holding sensitive data |
| Low | Anything else (for example Tier 3, or only internal or public data) |

## Who decides

- **The vendor's business owner always decides.** No one else's decision closes a change.
- **Consulted roles are named on every change they touch**: the **privacy officer** when the vendor holds personal data and the change touches it, **Procurement** when the change conflicts with the contract, and the **third-party risk lead** for assurance changes. The "Consulted" column below lists them.
- **Co-signing is narrower than consulting.** Every consulted role must co-sign a **high**-severity decision. At medium or low severity a consulted role is told and may comment, but does not have to sign, with one exception:
- Accepting a contract conflict always needs Procurement's co-signature, whatever the severity.

The independent reviewer read the first version of this section as "consulted only when a co-signature is needed" (docs/independent-review.md, reading A1). The wording above is the intended one.
- The vendor's **technical owner** applies a setting change when one is needed (switching a feature off, opting out of training).

## Due dates

High: 10 days. Medium: 30 days. Low: 60 days, all from the day the change is first seen.
When the contract gives a right to object to a new subprocessor, the decision is due 2 days before the objection deadline if that is sooner.

## The rules

| Rule | Catches | Severity | Consulted |
|---|---|---|---|
| AIW-01 | A subprocessor that is newly an AI provider: a new name, or an existing one whose purpose now describes AI. It is an AI provider when its name is on the known-provider list (compared without legal suffixes, so "Cohere Inc." is Cohere) or its purpose describes AI processing in any of the words in `policy.yaml` (for example machine learning, LLM, neural networks, inference, generative, speech- or voice-to-text, transcription, summarization) | The vendor's exposure | Privacy if the vendor holds personal data; Procurement if the subprocessor's location is outside the contract's allowed locations |
| AIW-07 | An AI subprocessor becomes effective sooner after it was first seen as AI than the contract's notice period, including when a later capture pulls its effective date forward | Medium | Procurement |
| AIW-02 | AI-training terms get looser, in the order never, opt-in, opt-out, always | Opt-in: low. Opt-out: the vendor's exposure, but at least medium. Always: high if the vendor holds sensitive data, else medium. Any move that breaks the contract (it prohibits training and the vendor moves to opt-out or always; or it allows opt-in only and the vendor moves to opt-out or always): high | Privacy if personal data; Procurement if the contract is broken. The technical owner applies an opt-out |
| AIW-03 | A new AI feature, or an existing one that starts using your content while on by default | On by default and using your content: the vendor's exposure. Otherwise (off by default, or not using your content): low | Privacy if the feature uses your content and the vendor holds personal data. The technical owner applies |
| AIW-08 | An AI feature's model provider changes, or a feature runs on a provider that is not in-house and not on the subprocessor list | Undisclosed provider: high if the vendor is Tier 1 or 2 and holds sensitive data, else medium. A change to a listed provider: one level below the vendor's exposure | Privacy if personal data; Procurement if the provider is undisclosed |
| AIW-04 | Retention gets longer | Beyond the contract's maximum: high. Otherwise one level below the vendor's exposure | Privacy if personal data; Procurement if beyond the contract |
| AIW-05 | Data can be processed in a new location the contract does not allow. Spellings are read as one place ("USA" is the United States) and a contract that allows the European Union allows each member state; the United Kingdom is not in it | High if the vendor holds sensitive data, else medium | Privacy if personal data; Procurement |
| AIW-06 | Assurance stops covering the vendor: the SOC 2 opinion becomes qualified; an AI subprocessor is newly carved out of the SOC 2 report; or a report's period ended more than 455 days ago (12 months plus a 3-month bridge) before a newer one was captured. This is checked over the whole history, so a report that went stale and was renewed late still counts once | Qualified: high for Tier 1, else medium. AI carve-out: medium. Stale report: high for Tier 1, medium for Tier 2, low for Tier 3 | Third-party risk lead |
| AIW-09 | A new or changed sentence in the vendor's own text mentions AI and no structured change in the same capture explains it. "Models" and "training" count only in an AI sense ("language models", "train our models", "model training"), not "pricing models" or "secure-coding training". A structured change explains a sentence that names it; a sentence that is not about training on your data is also explained by a short form of a changed feature's name, or, when the capture reduced AI use, by plainly saying AI use stopped (with no "unless" or "except") | Low. Medium when a new sentence mentions customer or client data (or "your data, content, code, messages, files or conversations", or "content you share") together with training or improving models, and the vendor's exposure is high or medium. Such a sentence is never explained by an unrelated change in the same capture | Privacy, in the medium case, if the vendor holds personal data |

## What is not a finding

Changes that reduce risk (training tightened, a feature switched off, retention shortened, a subprocessor removed),
a new subprocessor that is not an AI provider, a new location the contract allows, a renewed SOC 2 report,
and wording changes that do not mention AI.

## Standards each rule answers

| Rule | ISO/IEC 27001:2022 | ISO/IEC 42001:2023 | NIST AI RMF 1.0 | SOC 2 (2017 TSC) |
|---|---|---|---|---|
| All | A.5.22 monitoring, review and change management of supplier services | A.10.3 suppliers | GOVERN 6.1, MANAGE 3.1 | CC9.2 vendor risk |
| AIW-01, AIW-07, AIW-08 | A.5.21 ICT supply chain | A.10.2 allocating responsibilities | MAP 4.1 | CC9.2 |
| AIW-02, AIW-04, AIW-05 | A.5.20 supplier agreements | A.10.3 | GOVERN 6.1 | CC9.2, P-series privacy criteria where in scope |
| AIW-06 | A.5.22 | A.10.3 | MANAGE 3.1 | CC9.2 |
| AIW-09 | A.5.22 | A.10.3 | GOVERN 6.1 | CC9.2 |

Sector rules (OSFI B-10, DORA, NYDFS, Ontario Bill 194, PHIPA and HIPAA) are in [docs/sector-rules.md](docs/sector-rules.md).

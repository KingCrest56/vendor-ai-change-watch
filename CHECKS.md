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
- **Consulted roles co-sign** a high-severity decision: the **privacy officer** when the vendor holds personal data and the change touches it, **Procurement** when the change conflicts with the contract, and the **third-party risk lead** for assurance changes.
- Accepting a contract conflict always needs Procurement's co-signature, whatever the severity.
- The vendor's **technical owner** applies a setting change when one is needed (switching a feature off, opting out of training).

## Due dates

High: 10 days. Medium: 30 days. Low: 60 days, all from the day the change is first seen.
When the contract gives a right to object to a new subprocessor, the decision is due 2 days before the objection deadline if that is sooner.

## The rules

| Rule | Catches | Severity | Co-signs |
|---|---|---|---|
| AIW-01 | A new subprocessor that is an AI provider: its name is a known model provider, or its purpose describes AI processing (AI, machine learning, language or other models, inference, generative, speech-to-text or speech recognition, transcription, summarization) | The vendor's exposure | Privacy if the vendor holds personal data; Procurement if the subprocessor's location is outside the contract's allowed locations |
| AIW-07 | The same new AI subprocessor becomes effective sooner after it was first seen than the contract's notice period | Medium | Procurement |
| AIW-02 | AI-training terms get looser, in the order never, opt-in, opt-out, always | Opt-in: low. Opt-out: the vendor's exposure, but at least medium. Always: high if the vendor holds sensitive data, else medium. Any move that breaks the contract (it prohibits training and the vendor moves to opt-out or always; or it allows opt-in only and the vendor moves to opt-out or always): high | Privacy if personal data; Procurement if the contract is broken. The technical owner applies an opt-out |
| AIW-03 | A new AI feature, or an existing one that starts using your content while on by default | On by default and using your content: the vendor's exposure. Otherwise (off by default, or not using your content): low | Privacy if the feature uses your content and the vendor holds personal data. The technical owner applies |
| AIW-08 | An AI feature's model provider changes, or a feature runs on a provider that is not in-house and not on the subprocessor list | Undisclosed provider: high if the vendor is Tier 1 or 2 and holds sensitive data, else medium. A change to a listed provider: one level below the vendor's exposure | Privacy if personal data; Procurement if the provider is undisclosed |
| AIW-04 | Retention gets longer | Beyond the contract's maximum: high. Otherwise one level below the vendor's exposure | Privacy if personal data; Procurement if beyond the contract |
| AIW-05 | Data can be processed in a new location the contract does not allow | High if the vendor holds sensitive data, else medium | Privacy if personal data; Procurement |
| AIW-06 | Assurance stops covering the vendor: the SOC 2 opinion becomes qualified; an AI subprocessor is newly carved out of the SOC 2 report; or the newest report's period ended more than 455 days ago (12 months plus a 3-month bridge) | Qualified: high for Tier 1, else medium. AI carve-out: medium. Stale report: high for Tier 1, medium for Tier 2, low for Tier 3 | Third-party risk lead |
| AIW-09 | A new or changed sentence in the vendor's own text mentions AI (AI, artificial intelligence, machine learning, models, language models, generative, training) and no structured change in the same capture explains it | Low. Medium when a new sentence mentions customer or client data (or "your data, content, code, messages or files") together with training or improving models, and the vendor's exposure is high or medium | Privacy, in the medium case, if the vendor holds personal data |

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

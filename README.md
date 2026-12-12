# Vendor AI Change Watch

[![ci](https://github.com/KingCrest56/vendor-ai-change-watch/actions/workflows/ci.yml/badge.svg)](https://github.com/KingCrest56/vendor-ai-change-watch/actions/workflows/ci.yml)

**An approved call-notes vendor adds a U.S. transcription provider. The contract allows processing in Canada only. What needs to happen before the objection deadline?**

I built Vendor AI Change Watch to help a business owner answer that question. In the fictional Lumen Notes case, I would first ask which client calls, recordings or transcripts could reach the new provider. Its appearance on a vendor list warrants a review. Confirming the tenant's actual data flow takes separate evidence.

The weekly GitHub workflow compares **structured, fictional vendor disclosures**. Nine rules use the service, data and contract to assign severity, a due date and accountable roles. In the scenario, the Director of Client Services records an objection on 20 November, with Privacy and Procurement co-signing. The internal decision was due on 26 November and the contractual objection window ran to 31 December. [Vendor disclosure](snapshots/V-01/2026-11-16.yaml) · [Owner's decision](scenario/decisions/V-01-2026-11-16-AIW-01.yaml)

**Portfolio** · [Architecture and pilot decision](docs/security-architecture-review.md) · [LinkedIn case study (PDF)](docs/portfolio/vendor-ai-change-watch.pdf) · [Setting change and renewal evidence](docs/closure-evidence.md) · [September executive brief (PDF)](docs/portfolio/september-executive-brief.pdf)

**Who owns what.** The business owner decides whether to accept, turn off, renegotiate, object or exit. The gate validates the declared roles and required evidence references. A code owner reviews the record. The chain makes edits to recorded decisions detectable. A technical owner applies any configuration change. The GitHub demo uses one account for all roles. [Human oversight](docs/human-oversight.md)

> Independent project by Frank Akah. Acme Financial, its 15 vendors and its decisions are fictional. The project uses synthetic data. Live webpage capture requires separate integration and validation. The optional ServiceNow connector has been tested against a mock API.

![Vendor AI Change Watch case study preview. The first blind run detected 27 of 38 changes. The rerun detected 38 of 38 and matched 36 routing expectations.](docs/portfolio/social-preview.png)

## Results

| | |
|---|---|
| A fictional year: 15 vendors, 62 weekly captures, against a hand-written answer key | **40 of 40** planted AI changes caught, **40 of 40** with the expected severity and routing ([results](eval/results.md)) |
| Harmless changes (renewed SOC 2 reports, non-AI subprocessors, shorter retention, a feature switched off) | **0** raised by mistake out of 15; 3 harmless edits to AI wording sent to a person as low priority, by design |
| Weekly self-test: every kind of AI change planted into every vendor | **149 of 149** caught ([self-test](vendorwatch/selftest.py)); it already caught one weakness in itself during the build |
| Attacks on the optional AI note: invented quotes, risk ratings, recommendations, obeying a vendor's hidden instruction | **12 of 12** refused, falling back to a fixed template ([attacks](eval/explain_attacks.yaml)) |
| The same year with owners acting on the watch, and with nobody acting | Left alone, all 43 changes stay undecided and **all 8** contractual objection windows lapse. Acted on, none are open at year end; **2** windows were still missed by late decisions ([simulation](docs/simulation.md)) |
| Blind test: a separate reviewer (a fresh AI session with no access to the code) wrote 10 new vendors and an answer key | First run: **27 of 38** caught and **7 of 14** harmless changes raised by mistake. On the same cases after fixes: **38/38 detected**, **38/38 severity matches**, **36/38 routing matches**, **0/14 false alarms**. Both routing differences added a third-party risk reviewer for assurance changes. The business owner matched in both. [First run](eval/blind/first-run.md) · [Rerun](eval/blind/results.md) |
| Automated tests, run on every push | [Test suite](tests/), including the [closure and renewal example](tests/test_closure_example.py) |

The first answer key was written by the person who wrote the rules, so it shows the rules do what was intended, not
that the intent is complete. The blind test checked the intent: it found 11 misses and 7 false alarms, from seven
causes such as "Cohere Inc." not matching "Cohere" and "pricing models" counting as AI. Only the first run used unseen cases. The [independent review](docs/independent-review.md) shows each cause and its fix.

## See it working

- **Live issues:** the weekly watch has opened one issue per open change, each with the vendor's words, the due date
  and a prepared decision branch, plus a weekly status issue ([issues](https://github.com/KingCrest56/vendor-ai-change-watch/issues)).
- **A decision refused:** [pull request #6](https://github.com/KingCrest56/vendor-ai-change-watch/pull/6) accepts a new AI
  provider on the vendor's own say-so ("pre-approved and low risk"), signed by the wrong person, with no co-signatures
  and an expiry past the contract renewal. The decision check refuses it and lists all three problems.
- **A decision accepted:** [pull request #7](https://github.com/KingCrest56/vendor-ai-change-watch/pull/7) passed the
  check, was merged, and its hash is now on the append-only `decision-chain` branch.
- **Follow a setting change to closure.** Compare the tenant readbacks, verifier and renewal tickets in the [Quorum CRM workpaper](docs/closure-evidence.md).
- **Run as a control:** owners, six testable controls with audit test steps, KRIs and a rollout plan:
  [docs/control-testing.md](docs/control-testing.md).

## How a vendor change becomes a decision

```mermaid
flowchart TD
    V["Dated vendor disclosures"] --> R["Nine rules"]
    C["Vendor register and contract"] --> R
    R --> F["Finding and deadline"]
    F --> E["Optional AI selection of source excerpts"]
    F --> O["Business owner and required co-signers"]
    E --> O
    O --> G{"Decision checks pass?"}
    G -->|Revise| O
    G -->|Pass| H["Code-owner review and recorded decision"]
    F --> M["Executive report"]
    H --> M
```

## The nine rules

| Rule | Catches |
|---|---|
| AIW-01 | A newly disclosed AI processing role that may affect the tenant, with the applicable objection deadline |
| AIW-02 | AI-training terms got looser (never → opt-in → opt-out → always) |
| AIW-03 | A new AI feature, or one now on by default with your content |
| AIW-04 | Data kept longer, flagged high past the contract's maximum |
| AIW-05 | Data can go to a location the contract does not allow |
| AIW-06 | Assurance stopped covering the vendor: qualified SOC 2, AI provider carved out, report too old |
| AIW-07 | Less notice of a new AI provider than the contract requires |
| AIW-08 | An AI feature changed its model provider, or uses one the vendor never disclosed |
| AIW-09 | The vendor's words about AI changed with no matching change in its terms |

Severity, routing and standards mappings (ISO/IEC 27001 A.5.19 to A.5.22, ISO/IEC 42001 A.10, NIST AI RMF GOVERN 6
and MANAGE 3.1, SOC 2 CC9.2): [CHECKS.md](CHECKS.md).

## Tools it works with

| Tool | Used for |
|---|---|
| **GitHub Actions** | The weekly watch and self-test, the decision check on every pull request, the decision chain, CI |
| **GitHub Issues and pull requests** | One issue per change for its owner; the decision is a pull request, and merging it is the owner's Apply |
| **Branch rules and CODEOWNERS** | The check must pass and a code owner must approve before a decision counts |
| **ServiceNow** (optional) | Mock-tested Table API connector for creating, updating and closing tasks in the owning team's queue ([setup and test boundary](docs/servicenow.md)) |
| **Excel or Power BI** | `vendorwatch watch --csv out/` writes every change, owner, due date and decision as CSV |
| **Claude API** (optional) | Selects verified excerpts from the finding’s original capture. Local code renders the explanation and keeps the rules and owner decision separate |

## Monthly page for executives

One page a month, built only from the watch: seven key risk indicators with targets, the decisions executives need to
make, what changed, and who owns each open item. The [September example](docs/reports/monthly-2027-09.md) asks the VP, People to choose between renegotiating and exiting after a notice window lapsed. [All twelve reports](docs/reports/README.md).

## Try it

```bash
pip install -e ".[dev]"
vendorwatch watch --as-of 2026-12-09          # what is open today, by owner, with the self-test
vendorwatch eval                              # the fictional year against the answer key
vendorwatch selftest                          # plant every kind of AI change; fails on any miss
vendorwatch --decisions scenario/decisions gate --as-of 2027-10-31   # check a year of decisions
vendorwatch simulate                          # rebuild docs/simulation.md and the monthly reports
vendorwatch --decisions scenario/decisions report --month 2027-09 --as-of 2027-09-30
pytest -q
```

Captures follow [docs/snapshot-format.md](docs/snapshot-format.md). The fictional year is generated by
[scripts/make_scenario.py](scripts/make_scenario.py); a test fails if any capture is edited by hand.

## Limitations

- **It sees what vendors publish.** A vendor that adds AI without saying so is invisible to any watch of its pages.
  AIW-08 catches features that run on an undisclosed provider when the vendor names it somewhere; contract notice
  clauses, periodic attestation and the "I noticed a vendor change" form cover the rest.
- **Captures are fictional and structured.** In production they would come from trust centers, subprocessor pages and
  change notices (or a third-party risk platform), and turning a web page into a capture needs its own testing.
- **Recognizing an AI provider uses vocabulary and a list of provider names** ([policy.yaml](policy.yaml)). The blind
  test found 11 misses that way on its first run; the fixes widen the words but cannot list every way to describe AI.
  The wording rule (AIW-09) is the safety net, and a second fresh blind set is the next test.
- **The ServiceNow connector is tested against a mock** of the Table API, not yet a live instance.
- **One account holds every role in this demo**, so separation of duties is designed, not demonstrated.
- The framework and sector mappings are this project's reading, a starting point for control mapping, not legal advice.

## Further reading

- Of the 309 IT and security practitioners and leaders in Drata’s survey, 42% reported a standard process for assessing third-party AI risk. [Drata research](https://drata.com/blog/ai-blind-spot-vendor-risk)
- In Ncontracts’ 2026 survey, 72% of responding financial institutions reported partial visibility into which vendors use AI. [Ncontracts report](https://www.ncontracts.com/state-of-third-party-risk-management-survey-report)
- The [rule catalogue](CHECKS.md) and [sector mappings](docs/sector-rules.md) show which controls a reviewer could test and what additional evidence the organization would need.

## Why I built it

At MSH Americas, I created a shared review record for more than 20 AI and SaaS integrations so teams could see what data was involved, what evidence was missing and who owned the follow-up. This independent project applies that approach to changes after approval.

## Credit

I chose the problem and set the requirements: people decide, rules set severity, every claim is tested against known
answers, and a separate reviewer attacks it blind. I built the original implementation with Claude, which wrote most of its code. I used Codex for a follow-up architecture review, implementation changes and regression testing. Every number
above is reproduced by the tests and CI. The same method (rules set severity, AI selects supporting quotes, a person decides, and every
claim is tested against known answers) is behind my
[AI agent security review](https://github.com/KingCrest56/ai-agent-security-review).

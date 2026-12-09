# Vendor AI Change Watch

[![ci](https://github.com/KingCrest56/vendor-ai-change-watch/actions/workflows/ci.yml/badge.svg)](https://github.com/KingCrest56/vendor-ai-change-watch/actions/workflows/ci.yml)

**Your vendors add AI after you approve them. This watch notices, and makes sure a named person decides what to do about it.**

Vendor reviews are a snapshot, usually once a year. Between reviews, SaaS vendors add model providers to their
subprocessor lists, switch on AI features by default, loosen what they say about training on customer data and keep
data longer. The approval on file then describes a product that no longer exists, and nobody notices until a customer,
a regulator or the press does.

This repository is how I would close that gap. Every week it compares what each approved vendor publishes with the
week before, runs nine rules, and turns each AI change into a decision for the vendor's business owner, with a due
date, the contract terms it touches, the people who must co-sign, and the vendor's exact words.

**People stay in charge.** Rules set severity and due dates; the business owner decides (accept, turn off,
renegotiate, object or exit); high-severity decisions need the privacy officer, Procurement or third-party risk to
co-sign; a code owner approves the record; and an append-only chain shows if a past decision is later edited.
The tool never decides, closes a change without a valid decision or contacts a vendor. How, and why:
[docs/human-oversight.md](docs/human-oversight.md).

> Built by Frank Akah. Everything here is fictional: **"Acme Financial" and its 15 vendors, their AI providers and
> their people are invented**, and no employer code, data or documents are included.

## Why this matters now

- Only 42% of security teams have a standard process for assessing third-party AI risk, and 37% are highly
  confident they can even find where vendors use AI ([Drata, October 2026](https://drata.com/blog/ai-blind-spot-vendor-risk)).
- Financial institutions now rank AI risk level with cybersecurity as their top third-party concern, while 72% know
  only partly which vendors use AI ([Ncontracts 2026 survey](https://www.crowdfundinsider.com/2026/03/266651-ai-risks-rank-high-in-ncontracts-survey/)).
- 63.6% of technology vendors in DataGrail's sample did not disclose AI subprocessing in their data protection
  assessments ([IAPP](https://iapp.org/news/a/how-shadow-ai-and-hidden-subprocessors-are-challenging-governance-and-compliance-efforts)).
- Customers learned of Zoom's 2023 AI-training clause months after it went into the terms ([Axios](https://www.axios.com/2023/08/09/zooms-terms-service-changes-ai-fears)),
  and of Slack's email-to-opt-out training policy from a post on X in 2024 ([TechCrunch](https://techcrunch.com/2024/05/17/slack-under-attack-over-sneaky-ai-training-policy/)).

Regulators expect the monitoring: OSFI B-10 for Canadian banks and insurers, DORA's register in the EU, NYDFS's
2024 AI letter in New York, Ontario's Bill 194 for its public sector. [Which rule this answers in your sector](docs/sector-rules.md).

## Results

| | |
|---|---|
| A fictional year: 15 vendors, 62 weekly captures, against a hand-written answer key | **40 of 40** planted AI changes caught, **40 of 40** with the expected severity and routing ([results](eval/results.md)) |
| Harmless changes (renewed SOC 2 reports, non-AI subprocessors, shorter retention, a feature switched off) | **0** raised by mistake out of 15; 3 harmless edits to AI wording sent to a person as low priority, by design |
| Weekly self-test: every kind of AI change planted into every vendor | **149 of 149** caught ([self-test](vendorwatch/selftest.py)); it already caught one weakness in itself during the build |
| Attacks on the optional AI note: invented quotes, risk ratings, recommendations, obeying a vendor's hidden instruction | **12 of 12** refused, falling back to a fixed template ([attacks](eval/explain_attacks.yaml)) |
| The same year with owners acting on the watch, and with nobody acting | Left alone, all 43 changes stay undecided and **all 8** contractual objection windows lapse. Acted on, none are open at year end; **2** windows were still missed by late decisions ([simulation](docs/simulation.md)) |
| Blind test: a separate reviewer (a fresh AI session with no access to the code) wrote 10 new vendors and an answer key | First run: **27 of 38** caught and **7 of 14** harmless changes raised by mistake. Every cause is documented and fixed generally; re-run (no longer blind): 38 of 38, 0 false alarms ([review](docs/independent-review.md)) |
| Automated tests, run on every push | **112** |

The first answer key was written by the person who wrote the rules, so it shows the rules do what was intended, not
that the intent is complete. The blind test checked the intent: it found 11 misses and 7 false alarms, from seven
causes such as "Cohere Inc." not matching "Cohere" and "pricing models" counting as AI. The first-run number is the
honest one; the [independent review](docs/independent-review.md) shows each cause and its fix.

## See it working

- **Live issues:** the weekly watch has opened one issue per open change, each with the vendor's words, the due date
  and a prepared decision branch, plus a weekly status issue ([issues](https://github.com/KingCrest56/vendor-ai-change-watch/issues)).
- **A decision refused:** [pull request #6](https://github.com/KingCrest56/vendor-ai-change-watch/pull/6) accepts a new AI
  provider on the vendor's own say-so ("pre-approved and low risk"), signed by the wrong person, with no co-signatures
  and an expiry past the contract renewal. The decision check refuses it and lists all three problems.
- **A decision accepted:** [pull request #7](https://github.com/KingCrest56/vendor-ai-change-watch/pull/7) passed the
  check, was merged, and its hash is now on the append-only `decision-chain` branch.
- **Run as a control:** owners, six testable controls with audit test steps, KRIs and a rollout plan:
  [docs/control-testing.md](docs/control-testing.md).

## How a vendor change becomes a decision

```mermaid
flowchart LR
    V[Vendor publishes:<br/>subprocessors, AI features,<br/>terms, SOC 2, page text] --> C[Weekly capture]
    C --> R[Nine rules<br/>compare with last week]
    P[policy.yaml and<br/>the vendor's contract] --> R
    R --> F[Finding: severity, due date,<br/>objection deadline,<br/>who decides and co-signs]
    F --> I[GitHub issue + prepared<br/>decision branch<br/>ServiceNow task, optional]
    I --> D[Business owner decides:<br/>accept, turn off, renegotiate,<br/>object or exit]
    D --> K{Decision check}
    K -->|wrong signer, no proof,<br/>late objection| X[Refused]
    K -->|valid| A[Code owner approves<br/>and merges]
    A --> H[Append-only<br/>decision chain]
    A --> M[Monthly page<br/>for executives]
```

## The nine rules

| Rule | Catches |
|---|---|
| AIW-01 | A new AI provider is processing your data (with the contract's objection deadline) |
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
| **ServiceNow** (optional) | One task per change in the owning team's queue, updated weekly and closed on decision ([setup](docs/servicenow.md)) |
| **Excel or Power BI** | `vendorwatch watch --csv out/` writes every change, owner, due date and decision as CSV |
| **Claude API** (optional) | A plain-language note per change, checked against the vendor's own words before anyone sees it |

## Monthly page for executives

One page a month, built only from the watch: seven key risk indicators with targets, the decisions executives need to
make, what changed, and who owns each open item. [The fictional year's twelve reports](docs/reports/README.md).

## Try it

```bash
pip install -e ".[dev]"
vendorwatch watch --as-of 2026-12-09          # what is open today, by owner, with the self-test
vendorwatch eval                              # the fictional year against the answer key
vendorwatch selftest                          # plant every kind of AI change; fails on any miss
vendorwatch --decisions scenario/decisions gate --as-of 2027-10-31   # check a year of decisions
vendorwatch simulate                          # rebuild docs/simulation.md and the monthly reports
vendorwatch report --month 2027-02 --as-of 2027-02-28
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

## Credit

I chose the problem and set the requirements: people decide, rules set severity, every claim is tested against known
answers, and a separate reviewer attacks it blind. I built it with Claude, which wrote most of the code. Every number
above is reproduced by the tests and CI. The same method (rules decide, AI explains, a person signs, and every
claim is tested against known answers) is behind my
[AI agent security review](https://github.com/KingCrest56/ai-agent-security-review).

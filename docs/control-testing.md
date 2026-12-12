# Running it as a control: owners, testing and rollout

A tool is not a control until someone owns it, it runs on a schedule, and an auditor can test it. This page sets out
how the watch would run inside a third-party risk program, and how internal audit or a second-line reviewer would test
it. Everything named as evidence below exists in this repository.

## Who does what

| Activity | Business owner | Technical owner | Privacy | Procurement | Third-party risk (TPRM) | Watch maintainer | Internal audit |
|---|---|---|---|---|---|---|---|
| Keep the vendor register, contracts and owners current | Consulted | | | Consulted | **Accountable** | Responsible | |
| Run the weekly watch and self-test | | | | | Accountable | **Responsible** | |
| Decide on a change | **Accountable and responsible** | Consulted | Co-signs high, consulted otherwise | Co-signs high and every contract conflict | Co-signs high assurance changes | | |
| Apply a setting change (feature off, training opt-out) | Accountable | **Responsible** | | | | | |
| Approve the decision record (code owner) | | | | | **Responsible** | | |
| Change a rule, a threshold or the policy | | | Consulted | Consulted | **Accountable** | Responsible | Informed |
| Report key risk indicators monthly | Informed | | Informed | Informed | **Accountable** | Responsible | Informed |
| Test the controls below | | | | | | | **Responsible** |

## The controls and how to test them

| Control | What it does | Test of design | Test of operating effectiveness | Evidence |
|---|---|---|---|---|
| **VW-1 Weekly monitoring** | Every approved vendor is compared with its last capture each week, and the run proves it can still detect each kind of change | Read `.github/workflows/watch.yml`: a weekly schedule, the self-test runs in the same job, a miss fails the run and opens an alarm issue | Sample weeks from the Actions history. For each: the run completed, the self-test passed (149 of 149) or an alarm issue was opened and resolved | Actions run history; run artifacts kept 400 days; self-test alarm issues |
| **VW-2 Every change is owned and dated** | Each finding gets a named decider, consulted roles, a due date and, where the contract allows, an objection deadline | Rules in `vendorwatch/rules.py` and `policy.yaml`; routing in `owners.yaml`; known answers and the blind set check routing | Sample findings from the CSV export. Re-perform the due date from severity and the objection deadline from the contract | `vendorwatch watch --csv`; one GitHub issue per change |
| **VW-3 Decisions are authorised** | Only the business owner can decide; high severity needs co-signatures; a contract conflict needs Procurement; most outcomes need proof; an objection must be on time | `vendorwatch/decisions.py`; branch rules require the decision check and a code owner's approval | Sample merged decisions. Re-run `vendorwatch gate` on each. Confirm the approver differs from the decider in a real deployment | Decision-check comments on each pull request (PR #6 refused, PR #7 accepted); branch ruleset |
| **VW-4 Decision records cannot be quietly changed** | Each merged decision is hashed into an append-only chain on its own branch | `vendorwatch/decisions.py` chain functions and `.github/workflows/chain.yml` | Run `vendorwatch --decisions decisions chain verify --chain chain/chain.txt` against the `decision-chain` branch; edit a decision on a test branch and confirm the check fails | `decision-chain` branch; decision-check results |
| **VW-5 Late and expiring items escalate** | Past-due changes, objection deadlines and Tier 1 training changes reach executives monthly; decisions expire at the contract renewal | `exec_decisions` in `vendorwatch/report.py`; expiry rules in the decision check | Compare a month's report with the CSV for that month; every item meeting a rule appears | `docs/reports/`; monthly report issues |
| **VW-6 Rule changes are controlled** | A change to a rule or the policy is a reviewed pull request that must keep the known answers, the self-test and the tests passing | `.github/workflows/ci.yml`; `CODEOWNERS` | Sample merged changes to `policy.yaml` or `vendorwatch/`: each passed CI and was approved | Pull request history; CI runs; [independent review](independent-review.md) |

**What counts as an exception:** a week with no run and no alarm; a finding with no owner or a wrong due date; a
merged decision that fails `gate` on re-performance; a chain that does not verify; a past-due high change missing
from the monthly report; a rule change merged without passing CI.

When testing decision history, compare chain coverage with decisions already recorded on the base branch. A missing chain or a missing historical entry fails the explicit chain check. Newly proposed decisions may await their first entry. Keep a separately retained copy and limit who can change the workflow and chain branch in a live deployment.

## A worked test of a tenant setting

For a `turn_off` decision, trace the ticket from authorization to a dated tenant readback, then compare it with the setting observed by a separate reviewer. At renewal, sample the new evidence and the new decision. The [Quorum CRM workpaper](closure-evidence.md) includes two ticket IDs, a synthetic evidence file and a reproducible test. The gate checks the evidence reference. A reviewer judges whether the evidence supports closure.

## Key risk indicators

The monthly report carries seven, with targets: changes awaiting a decision, high changes past due, objection
deadlines missed this month, Tier 1 vendors that may now train on your data with no decision, median days to decide,
decisions expired or reopened, and self-test result. The target for "objection deadlines missed" is zero, because a
missed objection window cannot be recovered.

## Rolling it out

| Phase | Scope | Done when |
|---|---|---|
| 1. Pilot (2 to 4 weeks) | 10 Tier 1 vendors that hold sensitive data | Captures arrive weekly for each; owners have decided at least one real change; disputes are under 1 in 10 |
| 2. Expand | All Tier 1 and Tier 2 vendors | Captures come from the vendors' trust centers, subprocessor notices or the third-party risk platform, not by hand |
| 3. Embed | All approved vendors; KRIs to the risk committee | Internal audit has tested VW-1 to VW-6; the annual vendor review starts from the watch's decision log |

## Mapping

These controls support ISO/IEC 27001:2022 A.5.22 (monitoring and change management of supplier services),
ISO/IEC 42001:2023 A.10.3 (suppliers), NIST AI RMF MANAGE 3.1 (third-party AI risks monitored, with controls applied
and documented) and SOC 2 CC9.2 (vendor risk). Sector rules are in [sector-rules.md](sector-rules.md).

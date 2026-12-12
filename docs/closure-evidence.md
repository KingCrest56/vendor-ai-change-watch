# Closing a vendor training change at Quorum CRM

**Decision:** Keep using the CRM with customer-content training switched off for the Acme Financial tenant. The contract prohibits training on Acme data. The vendor changed its standard terms from no training to training unless a customer opts out. The Director of Sales Operations owns the response. Privacy and Procurement co-sign.

This worked example uses the dates, roles, tickets and outcomes in the fictional scenario. The admin readbacks below are **illustrative evidence** of what a reviewer would ask for. They come from a synthetic fixture. All roles in the GitHub demo share one account.

## Follow the evidence

| Date | Person or control | Action and evidence |
|---|---|---|
| 11 Jan 2027 | Weekly watch | Rule AIW-02 raises a high finding. Compare the [previous terms](../snapshots/V-04/2026-10-05.yaml) with the [new disclosure](../snapshots/V-04/2027-01-11.yaml) and the [contract in the vendor register](../vendors/register.yaml). The disclosure describes the vendor's terms. The tenant setting needs a separate check. |
| 17 Jan | Director of Sales Operations, Privacy Officer and Head of Procurement | The [first decision](../scenario/decisions/V-04-2027-01-11-AIW-02.yaml) records the opt-out and references CHG-4113. The CRM Platform Lead owns implementation. |
| 17 Jan | CRM Platform Lead | In the [sample ticket evidence](evidence/quorum-training.json), the admin readback for the Acme demo tenant changes from training enabled at 14:00 UTC to disabled at 14:06 UTC. |
| 17 Jan | Third-Party Risk Lead | At 15:10 UTC the reviewer reads the setting again in a separate read-only session. The tenant matches and training is disabled. That meets the acceptance criterion for the tenant setting. If the tenant or value differs, keep the implementation ticket open and return it to the CRM Platform Lead. |
| 30 Jun–3 Jul | Director of Sales Operations and control owners | The first decision expires on 30 June. On 1 July the watch reports it as lapsed. Under CHG-4115 the platform lead rechecks the same tenant and the reviewer repeats the readback. The [new decision](../scenario/decisions/V-04-2027-01-11-AIW-02--2.yaml) on 3 July records the renewed opt-out. The original decision stays in the history. |

**What would still need assurance?** The readback supports a conclusion about the tenant configuration. To assess how the vendor actually uses customer content, request vendor-side evidence scoped to that tenant and the applicable contract period. Record that follow-up separately.

**What the prototype verifies.** Its decision gate checks the declared roles, dates and evidence reference. A reviewer inspects the linked evidence. The [example test](../tests/test_closure_example.py) ties the sample tickets and readbacks to both decisions and replays expiry and renewal against the existing status logic. The test uses synthetic records throughout.

Run from the repository root after installing the development dependencies:

```sh
python -m pytest -q tests/test_closure_example.py
```

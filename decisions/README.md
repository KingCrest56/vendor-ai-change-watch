# Decisions

One file per decision: `<change-id>.yaml`, or `<change-id>--2.yaml` for a later re-decision (for example when the
contract renewal reopens it). The weekly watch prepares a branch with a template for each open change; the vendor's
business owner fills it in and opens a pull request. The decision check refuses a wrong signer, a missing
co-signature, missing proof, a placeholder, a future date, an objection after the deadline, or a decision that
outlives the contract renewal. A code owner approves the record, and the decision chain seals it once merged.

```yaml
change: V-07-2026-11-30-AIW-03
outcome: turn_off            # accept | turn_off | renegotiate | object | exit
decided_by: dir-it           # the vendor's business owner, from owners.yaml
co_signed_by: []             # every consulted role, for a high-severity change
date: 2026-12-09
expires: 2027-06-09          # at most 12 months, and not after the contract renewal
evidence: [CHG-4102]         # a ticket ID or an https link; required unless the outcome is accept
rationale: Switched Channel recap off for our tenant until a pilot with Privacy is reviewed.
```

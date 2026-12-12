# People decide. How the watch keeps it that way

## The loop

| Step | Who | What happens | What stops a shortcut |
|---|---|---|---|
| 1. Notice | The weekly watch | Compares each vendor's capture with the last one and runs nine rules | Rules, not a model, set severity and due dates |
| 2. Prove it still works | The weekly self-test | Plants every kind of AI change into every vendor (149 plants) and checks each is caught | A miss fails the run and opens an alarm issue |
| 3. Tell the owner | GitHub issue, and ServiceNow if connected | One issue per change, with the vendor's exact words, the contract terms it touches, the due date and a prepared decision branch | Vendor text is escaped so it cannot form links or mentions |
| 4. Decide | The vendor's business owner, plus co-signers for high severity | Accept, turn off, renegotiate, object or exit, recorded as a pull request | The decision check refuses a wrong signer, a missing co-signature, missing proof, a placeholder, a future date, an objection after the deadline or a decision that outlives the contract renewal |
| 5. Approve the record | A code owner | Reviews and merges the decision | Branch protection: the check must pass and a code owner must approve |
| 6. Keep it | The decision chain | Appends a hash of each merged decision to an append-only chain | Editing or deleting a signed decision, or the chain, is detected on every later pull request |
| 7. Escalate | The monthly report | Rules raise decisions for executives: high changes past due, objection deadlines missed this month or due within 14 days, Tier 1 vendors that may train on your data with no decision | Built only from the watch; nothing is typed by hand |
| 8. Reopen | The contract renewal | A decision cannot outlive the vendor's renewal date; the renewal reopens it | The decision check refuses a longer expiry |

## What the tool never does

It never accepts a change, closes an issue without a valid decision, merges a decision, sets severity with a
model, switches a vendor feature off, or contacts a vendor. Those are people's jobs.

## The optional AI note, and why it is boxed in

The finding is readable with the fixed template alone. With the optional service enabled, the model can select supporting words from the original disclosure. Local code writes the explanation.

- The request contains the rule title and up to 1,200 vendor-text characters. Only complete, matching excerpts from the finding’s own capture are eligible. Reviewer-directed passages are excluded from the request. The reviewer can inspect the underlying capture separately.
- An exact match in the submitted material is required. The displayed quote uses the full matching excerpt to preserve qualifications. Free-form summaries from older clients are validated and discarded. Model failure, unavailable evidence or an invalid selection returns the fixed template.
- The token ceiling is 400 and the request timeout is 30 seconds. A failed weekly self-test suppresses optional model calls. The 12 original rejection cases remain in the evaluation.
- The public project uses fictional disclosures. For a live pilot, Privacy and the service owner approve the source classification, purpose, provider terms and retention before enabling external calls.

The [architecture review](security-architecture-review.md) explains the data boundary and how to assess whether the optional call improves a reviewer’s decision.

## Why a person, and why this shape

- People over-trust automated output, and training alone does not fix it (Parasuraman and Manzey, 2010). So the
  issue leads with the vendor's own words and the contract term at stake, not a verdict, and the gate requires an evidence reference for the outcomes specified in policy.
- The EU AI Act asks those overseeing high-risk systems to be able to decide not to use, or to override, the
  system's output (Article 14). Here the output is only ever a prompt to decide.
- NIST AI RMF MANAGE 3.1 expects third-party AI risks to be regularly monitored with controls applied and
  documented; ISO/IEC 42001 A.10.3 covers suppliers; ISO/IEC 27001 A.5.22 covers monitoring and change
  management of supplier services. The watch is the monitoring; the decision log is the documentation.

## Intake and disputes

- **I noticed a vendor AI change** (issue form): anyone can report a vendor notice the watch has not caught.
  It is added to the next capture, so it gets the same rules, due date and decision path. A miss becomes a test.
- **This finding is wrong** (issue form): disputes are counted. A watch people learn to ignore is worse than none,
  so the target is fewer than 1 in 10 findings disputed and upheld. A finding stays open while disputed; only a
  decision closes it.

## Separation of duties, honestly

In this demo one GitHub account holds every role, so the design separates duties but the repository cannot
demonstrate it. In a real deployment each `CODEOWNERS` line and each role in `owners.yaml` names a different
person, and the repository admin's ability to bypass the branch rules is removed.

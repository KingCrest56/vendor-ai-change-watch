# Security architecture review for Vendor AI Change Watch

**My recommendation is to pilot the rules and owner workflow with fictional or approved public disclosures.** A live pilot needs a scoped source feed, separate approver identities and a private evidence store. I would start with the fixed explanation. I would enable external AI quote selection only if a comparison shows that it helps reviewers reach a sound decision faster.

## The business decision

Lumen Notes added a U.S. transcription provider. Acme’s contract allows processing in Canada. That disclosure warrants a review. It establishes neither which Acme features are enabled nor where a specific client’s audio went.

I would ask Client Services which workflows use recordings and transcripts, ask the platform owner for the tenant configuration, and ask the vendor to trace one fictional call. Procurement would confirm how to object, when notice was received and the actual deadline in the signed agreement. In the simulation, Client Services records its objection on 20 November with Privacy and Procurement. If production evidence showed an unexpected transfer, Security and Privacy would use the incident process alongside the contract review. [Disclosure](../snapshots/V-01/2026-11-16.yaml) · [Recorded decision](../scenario/decisions/V-01-2026-11-16-AIW-01.yaml)

## Trust boundaries and evidence

| Boundary | What this build demonstrates | Evidence I would require for live use |
|---|---|---|
| Vendor to review team | Structured fixtures carry the disclosure. Each finding points to the dated capture that supports it, including the original report for a time-based assurance lapse. | Procurement verifies the source and applicable product. Record retrieval time, source URL, version and last successful check separately from last content change. If collection fails, mark that vendor’s coverage unknown and follow its notice channel. |
| Organization to AI provider | The optional model receives the rule title and up to 1,200 characters of complete matching vendor excerpts. It selects quotes. Local code produces the explanation, severity, routing and dates. | Privacy and Architecture approve the exact fields, model deployment, processing locations, retention terms and subprocessors. Keep customer audio, contracts, nonpublic assurance reports, credentials and internal tickets in their approved stores. A length limit cannot classify personal data. |
| Reviewer to decision record | The gate checks declared decision roles, evidence references, timing and recorded history. The demo maps every role to one GitHub account. | Bind the owner, co-signers and reviewer to distinct authenticated identities. Sample an actual pull request and compare approvals with the delegation register. Test a renewal and access revocation. |
| Owner to technical implementation | A decision can be recorded before a technician verifies a setting. The Quorum CRM example links authorization, a ticket, a tenant readback, independent verification and a renewal decision. | Inspect a read-only tenant export for the right tenant, setting and time. Track the implementation ticket separately from the risk decision. Request provider-side evidence if the assertion concerns actual processing. [Worked test](closure-evidence.md) |
| Workflow to records and integrations | The weekly self-test, issue workflow and mock-tested ServiceNow connector demonstrate detection, routing and escalation. | Restrict repository and integration permissions. Send ticket references to the intended queue and keep supporting evidence private. Exercise task retries, duplicate prevention, reporting on failure, and recovery of the decision history from a separately retained copy. |
| Critical vendor to business continuity | The September report assigns the VP, People a decision after Talentry’s objection window lapses. | Identify other services using that subprocessor. Ask Operations for a manual fallback and exit impact. Have Procurement confirm export, deletion, replacement cost and service dependencies before the owner chooses. [September report](reports/monthly-2027-09.md) |

## How I would evaluate the optional AI

The scheduled workflow uses the fixed note unless an administrator supplies an API key. For an approved trial, the administrator can select a model with the `VENDORWATCH_MODEL` repository variable. A dated dry run keeps the model offline. If the self-test misses a planted change, the run fails. Only a live run opens a monitoring issue.

For the Lumen finding, the earlier prompt included 803 characters of vendor text. The revised prompt includes 85. Both counts cover the source passage only. A local test double reproduced the comparison without calling a model. This measures data exposure for one synthetic example. Live token cost, latency and reviewer time still need to be measured.

I would give reviewers the same unseen cases with either the fixed note or the optional excerpt selection, hiding which version they received where practical. Record time to a defensible recommendation, unsupported assertions, missed deadlines, template fallbacks, latency and cost per reviewed finding. Keep owner and co-signer accuracy separate. On the published rerun, detection was 38/38 and routing was 36/38. Before promoting a model or rule change, score a fresh, untouched set. Disable optional inference if the benefits do not justify the extra data processing. [Evaluation records](independent-review.md)

## How the framework mappings would be tested

| Reference | A review question | Evidence |
|---|---|---|
| NIST AI RMF MANAGE 3.1 | Can we show ongoing monitoring of an external AI dependency and what the owner did about a change? | Dated disclosure, scoped finding, decision and verified follow-up. [NIST AI RMF Core](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/) |
| ISO/IEC 27001 A.5.22 and ISO/IEC 42001 A.10.3 | Can the service owner explain the supplier change and the responsibilities assigned to each party? | Contract boundary, named owner, verification ticket and renewal review. [Project control catalogue](../CHECKS.md) · [ISO AI management system standard](https://www.iso.org/standard/42001) |
| OSFI Guideline B-10, for federally regulated financial institutions | How does the institution retain oversight of the subcontractor, concentration risk and the ability to exit? | Critical-service dependency record, monitoring history and an executive decision with an exit or continuity option. The Canada-only condition in Lumen is a fictional contract term. [OSFI guideline](https://www.osfi-bsif.gc.ca/en/guidance/guidance-library/third-party-risk-management-guideline) |

## What I adapted from industry practice

- **Atlassian publishes subprocessor details by product and purpose.** Some entries identify products with Rovo enabled. I would match a supplier update to the customer’s enabled features before asserting exposure. [Atlassian subprocessor list](https://www.atlassian.com/legal/sub-processors)
- **GitHub documents enterprise policy ownership and delegation for Copilot.** I would check both the enterprise policy and the effective organization setting, then identify who can change each. [GitHub Copilot enterprise policies](https://docs.github.com/en/copilot/how-tos/administer-copilot/manage-for-enterprise/manage-enterprise-policies)
- **Morgan Stanley pairs expert evaluation with user adoption.** Its implementation partner reports that more than 98% of advisor teams used the internal Assistant and describes its evaluation process. For the separate Debrief product, Morgan Stanley describes client consent and an advisor editing the follow-up email. I would borrow the expert evaluation and human review points, and measure adoption in our own pilot. These organizations are external examples. [Assistant case study](https://openai.com/index/morgan-stanley/) · [Morgan Stanley Debrief](https://www.morganstanley.com/press-releases/ai-at-morgan-stanley-debrief-launch)

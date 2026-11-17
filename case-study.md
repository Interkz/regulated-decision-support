# Case study: evidence-grounded claims decision support

**Status: Reconstructed Demo**

## 30-second summary

A claims specialist must decide whether a reported loss is supported by policy terms and case evidence. The reconstructed system assembles only the relevant evidence, drafts a cited recommendation, exposes uncertainty and conflicts, and requires a person to approve, revise, or escalate. It is designed to improve review quality and speed without delegating the decision itself.

## Three-minute path

### The original workflow problem

A reviewer receives a case record, supporting documents, policy wording, and prior guidance. The work is not merely document search: the reviewer must determine which version applies, reconcile facts, identify exclusions and missing evidence, explain the reasoning, and own the final outcome.

### Why a generic chatbot is insufficient

- It may cite the wrong policy version.
- Retrieval confidence is not decision confidence.
- Missing evidence can look like negative evidence.
- A plausible answer can hide a contradiction.
- The final decision must remain attributable to an authorized reviewer.
- Output must fit existing case systems and audit practices.

### Reconstructed approach

1. Normalize case facts and bind the applicable policy version.
2. Retrieve candidate policy clauses, guidance, and submitted evidence.
3. Reject sources that do not match product, date, jurisdiction, or authority.
4. Produce a structured draft: recommendation, supported facts, contrary evidence, missing information, and citations.
5. Run checks for citation completeness, unsupported claims, conflicts, and escalation rules.
6. Present the draft to a human reviewer with approve, revise, and escalate actions.
7. Log the evidence set, draft version, reviewer action, and final rationale.

### Human boundary

The system may organize evidence and draft a recommendation. It may not issue a final coverage decision, alter a payment, contact a claimant, or write back to the system of record without an authorized person's action.

## Deep technical notes

### Evidence model

Every assertion in the draft is linked to an evidence object with:

- stable document and section identifier;
- source type and authority level;
- effective date/version;
- case association;
- retrieval rationale;
- quoted span or normalized fact;
- access and confidentiality class.

### Output contract

The draft output contains:

- `recommendation`: likely covered, likely not covered, mixed, or insufficient evidence;
- `confidence`: calibrated band, not a raw model score;
- `supported_facts[]` with citations;
- `contrary_evidence[]` with citations;
- `missing_evidence[]`;
- `policy_analysis[]` with clause-level citations;
- `required_action`: approve, revise, request evidence, or escalate;
- `prohibited_actions[]` enforced outside the model.

### Evaluation design

Evaluation is case-based and workflow-specific. Initial tests cover correct policy version, citation completeness, unsupported assertions, contradictory evidence, missing-document abstention, prompt injection inside attachments, personally identifiable information in logs, reviewer override, and write-back authorization.

### Integration boundary

The model layer does not receive open-ended system access. An orchestration service fetches authorized records, constructs the evidence pack, validates structured output, runs policy checks, and exposes only approved write actions. Reviewer identity and action are written to the audit log.

## What this proves and does not prove

It proves that the workflow, provenance model, decision boundary, evaluation plan, failure modes, and review experience have been designed concretely. It does not prove model accuracy, production readiness, compliance, adoption, or business impact. Those require a controlled implementation, real domain review, and recorded results.

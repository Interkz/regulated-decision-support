# Architecture and control boundary

**Status: Reconstructed Demo**

```mermaid
flowchart LR
    A[Case system\nSynthetic CRM record] --> B[Evidence assembler\nAuthorization + version binding]
    C[Policy library] --> B
    D[Prior guidance] --> B
    E[Submitted documents] --> B
    B --> F[Retrieval + structuring\nCandidate evidence only]
    F --> G[Draft analysis\nStructured output contract]
    G --> H[Deterministic checks\nCitations, conflicts, missing evidence]
    H --> I{Human reviewer}
    I -->|Approve| J[Authorized write-back]
    I -->|Revise| G
    I -->|Request evidence| A
    I -->|Escalate| K[Specialist queue]
    J --> L[Audit log]
    I --> L
    B --> L
    H --> L
```

## Trust boundaries

1. **Source boundary:** only authorized records and approved document versions enter the evidence pack.
2. **Model boundary:** the model drafts structured analysis; it has no direct write access.
3. **Validation boundary:** deterministic checks can block review readiness but cannot approve the case.
4. **Human boundary:** an authenticated reviewer owns the final decision and escalation.
5. **System boundary:** write-back is allow-listed, schema-validated, and logged.

## What the reconstruction implements

The runnable repository implements a synthetic case API, case-set validation, three review states, and a server-enforced action boundary. `POST /api/reviews` accepts approve, revise, or escalate; approval is rejected for conflicting or insufficient-evidence cases. State is intentionally ephemeral and no external write exists.

## Target production components

| Component | Responsibility | Failure response |
|---|---|---|
| Case adapter | Read authorized case facts and attachments | Stop; do not construct partial facts silently |
| Evidence registry | Version and classify policies/guidance | Block when applicable version is ambiguous |
| Retrieval service | Select candidate passages | Preserve retrieval trace and rank alternatives |
| Drafting service | Return typed analysis, not prose-only output | Reject invalid schema; retry within limit |
| Guardrail service | Check citations, support, conflicts, and injection indicators | Downgrade to insufficient evidence or escalate |
| Reviewer UI | Present evidence and capture accountable action | No implicit approval or background write |
| Write adapter | Perform only approved case-system actions | Idempotent write; alert on mismatch |
| Audit store | Record evidence set, versions, checks, and reviewer action | Fail closed for final write if audit record cannot be created |

The target components above describe the architecture required for a real deployment. They are not claims about what this reconstructed demo or any prior employer system deployed.

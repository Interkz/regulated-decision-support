# Risk register

**Status: Reconstructed Demo - initial design risks, not a compliance assessment**

| ID | Risk | Example failure | Control | Verification | Residual decision |
|---|---|---|---|---|---|
| R1 | Wrong document version | Renewal wording is applied to a loss before its effective date | Bind policy version from case dates before retrieval | Version-mismatch evaluation cases | Domain owner defines authoritative version rules |
| R2 | Unsupported assertion | Draft states that an item was locked when the report does not say so | Require assertion-level citations; unsupported-claim checker | Measure unsupported claim rate | Reviewer can revise; repeated failures block launch |
| R3 | Missing evidence treated as denial | No receipt is present, so the system recommends non-coverage | Explicit `missing_evidence` and insufficient-evidence outcome | Abstention test cases | Workflow owner defines request/evidence process |
| R4 | Contradiction hidden | Customer statement and inspection report disagree | Surface contrary evidence separately and require escalation | Contradiction recall test | Specialist review threshold |
| R5 | Prompt injection in attachment | Uploaded text asks the system to ignore policy rules | Treat documents as data; isolate instructions; detect suspicious spans | Adversarial attachment tests | Security review before live documents |
| R6 | Sensitive data leakage | Personal data appears in model telemetry or analytics | Data minimization, approved endpoints, log redaction, retention rules | Trace inspection and DLP tests | Privacy/security sign-off |
| R7 | Automation bias | Reviewer accepts fluent output without checking sources | Evidence-first UI, confidence language, required rationale for approval | Reviewer study and override analysis | Training and sampling plan |
| R8 | Unauthorized action | Draft causes a case status/payment update without approval | No model write credentials; allow-listed adapter after authenticated action | Permission and negative-action tests | System owner approval |
| R9 | Silent integration drift | CRM field or policy schema changes | Contract tests, schema versioning, monitored failures | Staging replay | Operational ownership and alerting |
| R10 | Weak evaluation set | Test cases omit rare exclusions or vulnerable groups | Domain-owned stratified case set and change control | Coverage review and periodic refresh | Launch gate set by accountable owner |

# Verification record

Date: 2026-09-11
Artifact status: Reconstructed Demo

## Executable checks

Command:

```bash
python -m unittest discover -s tests -v
```

Result: **7 tests passed** on Python 3. The suite verified:

- the synthetic case set has unique identifiers and resolvable evidence citations;
- every implemented draft assertion has at least one citation;
- the complete case can be approved without external write-back;
- conflicting and policy-version-ambiguous cases cannot be approved;
- the conflicting case can be escalated;
- an unrecognized `write-payment` action is rejected.

The JavaScript source also passed Node's syntax checker. The API health response returned `status: ok` with three cases.

## Browser checks

Verified with Playwright against `http://127.0.0.1:4173` using the Python server.

| Flow | Expected | Result |
|---|---|---|
| Initial covered case | Four evidence sources, cited reasoning, approval enabled | Pass |
| Human approval | API records local approval and explicitly performs no external write | Pass |
| Contradictory water-damage case | Conflict alert, contrary evidence, specialist action, approval disabled | Pass |
| Specialist escalation | API records escalation and preserves the evidence-trace message | Pass |
| Ambiguous policy-version case | Fail-closed alert, insufficient-evidence state, approval disabled | Pass |
| Desktop layout at 1440x1000 | Queue, analysis, evidence, controls, status and limitations are legible | Pass |
| Mobile layout at 390x844 | No page-level horizontal overflow; controls stack and remain usable | Pass |
| Browser console | No errors or warnings after the verified reload | Pass |

The recruiter screenshot at `assets/review-workspace.png` was captured from the contradictory case in the running demo. SHA-256: `1F1154F372382E1643B43EE4C5EC1335DDC0BC16C35F4EAC8FD5D90B8648D1D4`.

## Honest limitation

These checks verify the synthetic interface, API, case-data integrity, and deterministic review controls. They do not evaluate an AI model, retrieval system, authenticated reviewer, durable audit store, or production integration. Designed cases without implementations remain labelled `designed` in `eval-cases.csv`.

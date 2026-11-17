# Evidence-grounded AI decision support

> A runnable demo of an insurance claim-review workflow: every claim in a recommendation cites its source, the case stops when evidence conflicts or is missing, and only a person can approve.

![Conflicting evidence is surfaced and approval is disabled](assets/review-workspace.png)

**Status: demo on synthetic data.** There is no model call: the recommendations are pre-written drafts standing in for LLM output. What this repository builds is everything around the model: the evidence records, the decision states, the server-side checks and the human approval step. The code is newly written and inspired by my insurance AI work. All people, documents and outcomes are synthetic; nothing comes from a real case or system.

## Why this project exists

The hard part of applied AI is often not producing an answer. It is building a workflow that knows which evidence applies, shows why a recommendation was made, stops when the evidence conflicts, and leaves consequential decisions with an authorized person.

This repository makes that design inspectable: how a workflow becomes evidence objects, typed decision states, deterministic controls, human review actions, an API boundary and a testable failure model.

## Try it in 60 seconds

Requires Python 3.10 or newer. No install, API key or network needed.

```bash
python server.py
```

Open [http://127.0.0.1:4173](http://127.0.0.1:4173), then:

1. **Bicycle theft:** every assertion has a citation and the evidence agrees. Approve it.
2. **Water damage:** a contrary document is shown beside the draft. Approve is disabled; escalation to a specialist is still available.
3. **Travel loss:** two policy versions could apply. The case is marked insufficient evidence and cannot be approved.

Run the control tests:

```bash
python -m unittest discover -s tests -v
```

They check that every draft assertion cites existing evidence, that the complete case can be approved, that conflicting and version-ambiguous cases are rejected by the server, that escalation works, and that unknown actions are refused.

## What is implemented

- A zero-dependency Python server with `GET /api/health`, `GET /api/cases` and `POST /api/reviews`.
- Server-side enforcement: the API refuses approval when evidence is conflicting or insufficient, whatever the UI sends.
- Three review states: supported, contradictory, and blocked by source-version ambiguity.
- Assertion-level citations, missing-evidence and contrary-evidence sections, and explicit confidence language.
- Approve, revise and escalate actions. The demo never writes to an external system.
- Seven control tests, and an interface that works at desktop and mobile widths.

The code lives in three places: [`server.py`](server.py) holds the API and review rules, [`demo/cases.json`](demo/cases.json) is the synthetic evidence set, and [`demo/`](demo/) is the interface.

## System boundary

```mermaid
flowchart LR
    A[Authorized case sources] --> B[Evidence assembly and version binding]
    B --> C[Retrieval and structured draft]
    C --> D[Deterministic checks]
    D --> E{Human reviewer}
    E -->|Approve| F[Allow-listed write adapter]
    E -->|Revise| C
    E -->|Escalate| G[Specialist queue]
    B --> H[Audit trace]
    D --> H
    E --> H
```

Built here: the evidence set, the API, the review interface and the review-action rules. Designed in the diagram but not built here: retrieval, model generation, identity, durable audit storage and write-back to a system of record.

## Where to look

- **30 seconds:** the screenshot above.
- **3 minutes:** run the demo, then read [case-study.md](case-study.md).
- **Technical review:** [server.py](server.py), [tests/test_controls.py](tests/test_controls.py), [architecture.md](architecture.md), [eval-cases.csv](eval-cases.csv) (planned evaluation cases for a model-backed version) and [risk-register.md](risk-register.md).

## What this shows

How I turn a review process into evidence records, decision states and checks a reviewer can't skip, with tests that fail if the controls are removed.

## What it does not show

- Model accuracy, retrieval quality or production readiness.
- Deployment, adoption, time saved or business impact.
- Regulatory compliance or approval by an insurer, employer or domain reviewer.
- That a human-review button alone makes an AI system safe.

Next step: a model-backed version, evaluated on cases reviewed by domain experts, with recorded results for citation completeness, unsupported claims, abstention, contradiction handling and reviewer correction effort.

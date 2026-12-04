# Mission Control | Agent orchestration demo

A small, runnable portfolio edition of Ergorum Mission Control's architectural ideas: dependency-aware work, swappable workers, bounded retries and evidence-gated completion. It is an independent teaching implementation, not the private production controller.

## What the recorded run proves

- Independent implementation and documentation tasks can execute concurrently.
- QA is admitted only after both dependencies complete.
- A deliberately failed QA attempt retries and passes all three sample cases.
- Failed or unverified work blocks dependent tasks.

Inspect the [recorded execution report](examples/report.json) and [HTML timeline source](examples/report.html). Four unit tests cover the sample run, invalid graphs and failure propagation.

## Run locally

Requires Python 3.10+; no packages, accounts, keys or network access.

```sh
python run_demo.py
python -m unittest discover -s tests -v
```

The sample planner creates a dependency graph for a tiny Python utility. Independent implementation and documentation tasks can run concurrently. QA checks the actual implementation against sample cases; the first QA attempt deliberately simulates a transient error so recovery is visible. A failed dependency blocks downstream work.

Open `demo-output/report.html` in a browser to explore the actual task timeline. The JSON report contains attempts, state transitions and evidence; `demo-output/workspace` holds the generated sample files.

## Architecture

```mermaid
flowchart TD
    P[Sample planner] --> G[Dependency graph]
    G --> S[Scheduler]
    S --> W[Provider interface]
    W --> I[Implementation worker]
    W --> D[Documentation worker]
    I --> Q[QA checks]
    D --> Q
    Q --> E[Evidence and run report]
    Q -. bounded retry .-> S
```

| File | Purpose |
| --- | --- |
| orchestrator.py | Task contracts, dependency admission, retries, evidence |
| run_demo.py | Deterministic local workers and sample project |
| tests/test_orchestrator.py | Graph, retry, blocking and evidence tests |
| docs/architecture.md | Boundaries and production evolution |
| examples/report.html | Recorded example run |

The provider is intentionally deterministic: no claim of live LLM autonomy, cloud execution or production readiness. No arbitrary shell execution, deployment credentials, real workspaces or production source/history are included. Review and permission are required before adapting the public demonstration to external actions.

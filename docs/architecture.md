# Architecture and boundaries

The graph is validated before dispatch. A task becomes runnable only after all dependencies complete. Independent work uses a bounded thread pool. Worker exceptions or missing verified evidence consume one attempt; exhausted tasks fail and their dependents block. The report is an inspectable record of what happened.

`Worker` is the provider interface. A real agent adapter would need explicit permissions, isolated workspaces, output validation and independent QA. The sample worker only writes its own fixed demonstration code and checks three cases. Evidence here is local, not an attestation against a malicious worker.

Production evolution: durable state, leases and fencing for late results, quotas, immutable artifact references, authenticated human approvals and separate deployment authority. These are architectural considerations, not implemented features in this edition.

No production relay, remote command interface, private infrastructure, API keys or proprietary scheduler code is included.

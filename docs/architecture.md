# ChipForge Architecture

ChipForge is built around deterministic orchestration, traceable artifacts, and
human-controlled signoff.

## Runtime Layers

1. Workspace layer
   - Owns the canonical project layout.
   - Computes content hashes from input directories only.
   - Writes JSON artifacts atomically.

2. Gate layer
   - Implements deterministic quality gates.
   - Produces structured `GateResult` objects.
   - Every issue includes root cause, suggestion, and a patch direction.

3. Orchestration layer
   - Executes a dependency graph with bounded async parallelism.
   - Caches gate results by input hash, gate id, and tool versions.
   - Emits structured JSONL logs for auditability.

4. Interface layer
   - CLI has no third-party dependencies.
   - FastAPI is optional and can be deployed behind enterprise auth, queues, and workers.

5. Execution layer
   - Local runner supports timeout, retries, output capture, and structured events.
   - Docker runner wraps commands with isolated, network-disabled containers.
   - Kubernetes builder emits deterministic Job specs for distributed workers.

6. Security layer
   - RBAC primitives separate read, run, write, review, approve, and admin actions.
   - Signoff approval is modeled separately from signoff review.

## Gate DAG

```text
spec
  -> rtl_lint
      -> simulation -> coverage
      -> synthesis  -> timing
                   \-> physical
coverage + timing + physical -> signoff_review
```

## Scaling Path

- Replace local gate actions with queue-submitted workers.
- Use Redis/RabbitMQ for task dispatch.
- Store run records in PostgreSQL.
- Store large artifacts in S3/MinIO.
- Use Docker/Kubernetes runners for sandboxed EDA tools.
- Keep the same `GateResult` contract so local and distributed runs are compatible.

## Signoff Boundary

ChipForge can summarize evidence, explain failures, and suggest patches. It does
not claim final signoff; the signoff gate produces `review_required` by design.

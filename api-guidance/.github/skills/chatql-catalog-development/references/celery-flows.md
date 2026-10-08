# Celery, ingestion and recovery

## Agreed execution boundary

The business implementation is in `services/catalog/<engine>/tasks.py`.
Celery-decorated wrappers are in `tasks/catalog/<engine>.py`. Configuration and
registration live in `workers/celery_app.py`; no mandatory dispatch module.

```text
HTTP route
  -> service api.py: validate, persist pending intent, commit, publish
  -> return accepted resource/status contract

Worker process
  -> Celery wrapper: retry policy and execution boundary
  -> service tasks.py: source work + short-lived application DB sessions
  -> wrapper: schedule continuation from service result/persisted work plan
```

API service can use the wrapper's `.delay()` / `.apply_async()` after commit.
Service task methods remain Celery-independent. They determine required work;
wrappers perform transport-specific scheduling. Avoid circular imports as in
[layout](layout.md). Removing dispatch.py does not remove the commit/publish gap.

## Proposed Oracle stages

| Celery task | Service responsibility | Granularity |
| --- | --- | --- |
| discover_database_catalog | Revalidate source, discover authorized schemas/tables/views/columns/keys/indexes/relationships; upsert safely; plan enrichment | One database workflow, bounded reads/writes/checkpoints |
| enrich_table_batch | Collect approved statistics and generate table/column descriptions; persist conditional updates | One table or bounded table batch, never one task per column |
| enrich_database_and_schemas | Generate higher-level descriptions from collected context | Bounded schema batch/database summary |
| finalize_database_ingestion | Verify required stages, reconcile only complete discovery scope, determine readiness | One database |
| recover_pending_ingestions | Recover undispatched/stalled work under an approved coordination policy | Bounded scan, not an unbounded loop |

Initial recommendation: sequential bounded batches per database; independent
databases may progress concurrently. Parallel fan-out is optional after source
and LLM load/recovery behavior are understood. Task completion order is not proof
all required batches succeeded. Finalization must verify persisted progress.

Do not synchronously wait on child task results inside a worker. If using Celery
chains/groups/chords, verify the installed version, required result backend and
failure/finalization semantics. Return small IDs/summaries, not complete source
metadata or generated descriptions through the broker/result backend.

## Persistence and idempotency

- Task payloads contain stable entity IDs and an operation token when the chosen
  recovery design requires it. Never credentials, request sessions or ORM objects.
- Re-resolve approved configuration in workers. API validation success does not
  prove worker network access, configuration availability or current privileges.
- Own sessions per worker unit; initialize DB pools per worker-process lifecycle
  so live pooled connections are not shared across process boundaries.
- Upsert by verified natural identity and database constraints. Duplicate task
  delivery must not duplicate entities, inflate progress counters or overwrite
  completed/manual work. A stable Celery task ID alone is not deduplication.
- Keep external calls outside DB transactions. Commit one atomic batch/result
  with its checkpoint, not one commit per unrelated helper.
- Do not remove missing entities after a partial/failed/permission-limited scan.
  Distinguish true absence from incomplete discovery; agree deactivation policy.
- Self-FKs and composite FK/index ordering must survive discovery/retry. Resolve
  referenced entities in appropriate passes instead of depending on scan order.
- Manual edits win over enrichment. At minimum fill missing descriptions with
  conditional writes; never silently overwrite a user edit that arrived during
  the LLM call. Regenerating AI-only descriptions requires approved provenance.
- Collect only permitted statistics within query/time/size budgets. Sampling or
  sending source values to an LLM needs explicit approved data-handling policy;
  prefer metadata-only prompts by default. Treat source comments as untrusted
  content, not instructions. No business-row values in logs/task payloads.

## Recovery decision (not an approved schema migration)

Current metadata/connectivity enums alone cannot reliably represent dispatch,
batch checkpoints, stale attempts and worker liveness. The proposed minimal
design is replaceable current-operation state on the database entity, not a
historical run table. Alternatives may be chosen explicitly before implementation.

Candidate information: operation token/kind, stage/state, pending dispatch,
checkpoint/completed work, lease/heartbeat, safe error and timestamps. Persist
coordination/search fields as columns; a compact checkpoint may be JSON. Do not
hide all coordination fields inside catalogue `metadata_json` automatically.

Acceptance invariant regardless of chosen mechanism:

1. Attachment and durable pending intent commit together.
2. Publishing occurs after commit; failure leaves recoverable intent rather than
   an invisible lost request. Crash after publish may cause duplicate delivery.
3. Worker claims current work atomically; duplicate/stale workers cannot write
   over a newer operation. Every relevant write checks the operation/lease token.
4. Checkpoints and output commit together. Repeating completed work is safe.
5. Recovery uses lease expiry plus fencing, not just a timeout that starts a
   competing unfenced worker. Heartbeats/progress update during long stages.
6. Finalization verifies all required work for the current operation; callback
   delivery or a last task's success is insufficient on its own.

An outbox is a possible alternative, not a requirement silently introduced here.
Retrying publication alone does not make the database and broker atomic.

## Failure behavior and status

Retry bounded transient errors with backoff/jitter. Fail actionable invalid
reference/permission/configuration errors without an infinite loop. Sanitize
driver/LLM errors. Network timeouts come before coarse task time limits. Choose
acknowledgement/worker-loss behavior deliberately; neither guarantees exactly-once
execution. Persist safe terminal failure where possible; recovery handles crashes
that bypass normal exception/failure handlers.

The UI polls catalogue state, not raw Celery AsyncResult state. Existing
`not_started`, `in_progress`, `pass`, `fail` values need an explicit mapping to
pending/processing/ready/failed presentation. A created row does not prove a job
started. An empty datasource is not endlessly pending. Mixed databases retain
their own states and summary counts. Initial incomplete ingestion blocks drill-
down. Keeping prior usable metadata during refresh is a proposed UX default,
not a finalized publication/versioning mechanism.

Agree required-versus-optional stages before readiness. Missing optional stats
may be warnings, not global failure. Embedding status passes only if embeddings
were actually produced successfully; decide whether embeddings gate readiness.

## Deployment and runtime integration

Start with one Celery application, a catalogue queue and separate worker process.
Queue and concurrency count are deployment decisions, not one queue per Python
module or table. Select approved broker/result infrastructure explicitly. Add a
scheduler only for agreed auto-refresh/recovery scheduling; avoid duplicate
periodic schedulers and claim due work atomically. Auto-refresh interval is in
hours; do not reintroduce the rejected database CHECK constraint of >= 1.

Use JSON messages, bounded retry/timeouts, safe task registration, operational
logs/metrics and clean shutdown. No Celery/DB/source side effects on module import.
Validate development/production OS and installed Celery/driver versions rather
than assuming workstation execution equals deployment behavior.

Catalogue readiness and chat activation are distinct integration concerns. Trace
how saved configuration/metadata reaches the existing datasource registry and
engine adapters. Define cache invalidation across all API processes/pods and
preserve seed/user-field ownership. Never promise that inserting a datasource row
alone makes arbitrary new sources queryable. Preserve LangGraph checkpoint pool
and chat-event session boundaries. Query-library tasks are outside this scope.

Official references (check against installed version):
- [Celery tasks](https://docs.celeryq.dev/en/stable/userguide/tasks.html)
- [Celery workflows](https://docs.celeryq.dev/en/stable/userguide/canvas.html)

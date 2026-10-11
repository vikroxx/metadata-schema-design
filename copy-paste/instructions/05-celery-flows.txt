# Workers and recovery

One Celery app, thin engine-specific wrappers, ordinary business methods in
services/catalog/oracle/tasks.py; shared jobs.py owns operational persistence.
No dispatch.py, generic engine business framework or import-time network I/O.

## Pipeline

Connectivity > complete structure > metadata curation > table/column descriptions
> schema summaries > database description > enrichment finalization.
Structure unlocks browsing. Initial descriptions save automatically. Explicit
regeneration reuses helpers but stores proposals in the job result, not catalogue.
Assume initial enrichment finishes before admin editing. No special initial-edit
race/provenance system. Later refresh preserves descriptions, fills missing/new ones.

| Responsibility | Unit |
|---|---|
| check_connectivity | Database |
| discover_schema | Database structure, bounded reads and complete publication |
| curate_table_metadata | Table/batch; policy interface until stats agreed |
| generate_table_descriptions | Table with token-bounded column batches |
| generate_schema_description | Schema after table summaries |
| generate_database_description | Database after schema summaries |
| finalize_catalogue | Verify persisted required work |
| scan_due_catalogue_work | Minute Beat scan, atomic due-work claim |
| recover_pending_jobs / expire_results | Bounded recovery/cleanup |

Datatype statistics remain deferred: no speculative collection queries, sampling or
fake success. Build interface/tests using synthetic curated metadata. Without configured
policy report deferred/not-configured honestly. Existing collectors may be reused only
after current-source and policy inspection. Do not proceed silently past failed curation.

## Long generation

API persists job/publishes, returns 202; never AsyncResult.get() in HTTP. Worker reads
saved metadata/context, generates bounded batches, checkpoints results, validates IDs
and completeness, then marks ready. UI short-polls and fetches result; no SSE required.
Gateway timeouts no longer bound work; source/LLM timeouts and retries still apply.
No one task per column or synchronous waits on queued child tasks. Sequential batches
with checkpoints suffice; wrappers schedule continuation. Chords require verified
result-backend support. Wide-table outputs must not silently omit truncated columns.

## Status/time

Catalogue enums remain not_started/in_progress/pass/fail. Job lifecycle is separate.
Queued is not started. Actual stage sets in_progress; dependencies remain not_started.
Complete structure sets schema_status=pass and schema_updated_at. Prior complete
catalogue stays browsable during later failures. Partial scans cannot imply deletion
or replace complete visible structure; reconcile the current source scope explicitly.

refreshed_at means accepted trigger, not Beat tick/worker start. updated_at means
successful finalized collection results, not heartbeat/status/partial batch/manual edit.
No-change success still advances results time. Failures preserve previous results time.
Initial/full metadata enrichment remains in_progress through descriptions and advances
metadata_updated_at at successful finalization. Internal stage is job coordination.
Manual generation never resets database collection statuses. connectivity_checked_at
records last completed check (pass or fail).

Beat scans every minute, connectivity every 24h for active databases even when Off.
Schema/metadata interval null/24/168/720 hours. First onboarding always runs. Future
manual refresh reuses pipeline and verifies connectivity. Don't reset trigger timestamps
every tick. Bounded retry/recovery; no endless polling/requeue for terminal failures.

## Transactions/concurrency/deployment

Commit attachment + pending intent together, publish afterward. Recover unpublished
intent; post-publish crashes can duplicate delivery. Atomic claims, leases plus attempt
fencing prevent stale worker writes. Task ID alone is not deduplication. Checkpoint and
output commit together. Repeated request idempotency and active-work conflict checks
must work across processes, not local memory. Detect/recover stalled work.

Short worker-owned sessions, no transaction across source/LLM calls. Task payloads are
IDs/tokens, not credentials/ORM sessions. Initialize pools per process. Bounded backoff
for transient errors; terminal configuration/permission errors sanitized. Preserve
self/composite relationships and index ordering. Don't remove entities on partial scans.
One app, approved broker, JSON serialization, bounded concurrency. Recommend short
maintenance vs long catalogue queues; verify deployment rather than invent URLs/install
infrastructure. Keep chat/LangGraph/checkpoints/SSE unchanged. Inspect retrieval/cache/
embedding freshness on save and integrate existing mechanisms; never fabricate embedding
success. Query library is out of scope.

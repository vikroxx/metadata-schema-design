# Catalogue model changes and job storage

Revalidate app/db/models.py before migration. The list below is a design delta, not
proof of current API state. Reuse equivalent fields; don't copy a prototype model file.

## Minimal catalogue delta

| Model | Addition/reuse |
|---|---|
| Datasource | Nullable description if absent |
| OracleDatabase | schema_status using existing ConnectionStatus values |
| OracleDatabase | Nullable schema_refreshed_at, schema_updated_at |
| OracleDatabase | Nullable connectivity_checked_at |
| Database/schema/table/column | Reuse description, no AI/manual split |
| Table/column | Reuse metadata_json, metrics policy deferred |
| OracleDatabase | Existing nullable integer auto_refresh_interval_hours; API accepts null/24/168/720 |

Use existing Oracle-compatible enums, timezone-aware timestamp and JSON/CLOB conventions.
Do not add refresh >=1 DB check, SQL enum for refresh frequencies, persisted counts,
is_dirty, ai_description, unsaved_description or description history. Derive counts,
PK/index facts from existing structure; avoid redundant flags. Keep source names/types
immutable through API. Schema/user is OracleSchema, not an application user.
Explorer availability derives from a completed structural publication, not latest
connectivity/enrichment pass. Do not backfill success merely because partial rows exist.
Model uniqueness must match verified source identity, not a guessed service-name rule.

## One authoritative operational job store

Default proposal: a small CatalogJob SQLModel in the existing application DB. Reuse
existing equivalent infrastructure if discovered. An approved shared Redis store can
replace it after explicit deployment confirmation; don't build both state systems.
This is expiring operational coordination/results, not catalogue-version history.

Candidate fields (adapt to established repo ID/user conventions):
- id: job ID, preferably UUID, primary key.
- kind: onboarding/refresh/connectivity/description_generation.
- entity_type, entity_id: validated target; polymorphic IDs require service-level
  existence/ancestry checks because a single FK cannot target three tables.
- requested_by: actual authenticated identity, nullable for scheduled work.
- status: queued/running/completed/failed/closed. API generation maps completed to
  ready while unhandled proposals remain. Do not reuse catalogue ConnectionStatus.
- request_json: generation scope/context and bounded stage/batch checkpoints.
- result_json: validated proposed descriptions, sanitized error or handled-item IDs.
- created_at, updated_at: ordinary operation lifecycle.
- lease_expires_at, attempt_token: recovery lease plus fencing against stale writes.
- expires_at: result retention/cleanup. Never expire active work just by creation age.

Index target/owner lookup, due queued work, expired leases and cleanup fields as needed;
no blanket index on every field. Idempotency-key storage and atomic active-work claims
must follow verified infrastructure. If a field/index is necessary for correct claims,
add it explicitly rather than hiding searchable state in metadata_json.

Commit attachment + pending job in one transaction. Publishing after commit and a
recovery scan close the lost-publication gap; duplicates remain possible and must be
safe. All relevant worker writes check current attempt token. Checkpoint results
and batch completion atomically. Handle task loss, not only caught exceptions.

## Proposal lifecycle

Job belongs to requesting administrator and target. API authorizes every status,
lookup/result/dismiss and save-with-job operation. Retrieval does not mark handled.
Explicit user Generate writes proposals only; ordinary PATCH persists accepted text.
Single save handles that proposal item; bulk save handles only its changed columns.
Table and column handled state are independent. A generated value identical to saved
text needs no write and is considered already handled. Once all items handled, close
the proposal; explicit Discard closes it too. Never reapply discarded/saved outputs on
return. Bound JSON and context lengths; cleanup terminal jobs after agreed retention.
Store no raw source rows, passwords/DSNs or unredacted errors in jobs/logs.

## Migration constraints

Preserve current Alembic history; add a new reviewed revision. Autogenerate is a start,
not proof that Oracle enums/checks/custom CLOB types are correct. Fresh/backfill logic
must not fabricate catalogue success. Generate/test offline where supported. Do not
run upgrade/downgrade against a live/shared database without explicit target approval.
Do not squash to one migration just because the early prototype did so.

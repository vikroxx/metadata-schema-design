# Decisions, evidence and verification

## Status of agreements

| Topic | Status |
| --- | --- |
| Engine-specific connection/discovery and metadata services | Agreed |
| `services/catalog/datasource.py`; engine folders with `api.py` + `tasks.py` | Agreed |
| Thin Celery wrappers; `workers/celery_app.py`; no dispatch.py initially | Agreed |
| Bounded table/target/graph-entity work rather than per-column tasks | Agreed |
| Inline descriptions, immutable datasource name/engine, approved explorer UX | Agreed |
| No raw connection configuration from UI; authorized environment references | Agreed |
| No metadata-version/run history tables or audit-history screens | Agreed scope exclusion |
| Detailed route/schema names and HTTP statuses | Proposed contract; reconcile before implementation |
| Delete/deactivate/detach and existing thread retention | Not finalized; defer public endpoints |
| Operation-state columns/JSON, leases, fencing and durable dispatch mechanism | Proposed; storage decision required before worker implementation |
| Sequential batches, single catalogue queue | Recommended starting point, not deployment fact |
| Broker, result backend, scheduler and installed Celery version | Requires deployment agreement |
| Retain prior usable catalogue during refresh | Proposed UX; publication/visibility strategy unresolved |
| Mandatory enrichment/embedding stages for readiness | Requires explicit policy |
| Human-vs-generated description provenance and regeneration | Manual edits must be protected; exact model unresolved |
| Database identity, same names across connections, duplicate constraint scope | Verify source/configuration identity and actual model before finalizing |
| Admin entitlement transport and concurrency edit protocol | Reuse established contract or finalize explicitly; do not invent |

Do not turn these undecided items into implementation defaults merely because a
skill exists. For unaffected CRUD work proceed within settled boundaries; pause
only the implementation that depends on a missing decision.

## Evidence boundaries

The separate design repo's models and wireframes are references, not the current
application schema. Earlier local inspection found no Datasource.description;
check the API model before proposing a migration. Database/schema counts in the
Oracle UX are derived from stored catalogue children, not invented statistics
JSON fields. Source-reported runtime caveats from earlier review (fixed datasource
keys, JSON metadata, local caches, seeder overwrites) must be rechecked against the
current checkout. Do not repeat them as a newly verified defect.

## Focused verification

| Area | Required evidence for an implementation task |
| --- | --- |
| API authorization | Authenticated BFF/service boundary, denied management access, missing/foreign parent-resource handling |
| CRUD | Create/list/detail/PATCH, immutable/unknown field rejection, omitted vs null, stable pagination/filter behavior, edit conflict |
| Connection | Allowed reference resolution, redacted failures, restricted metadata access, single-target/multi-target selection, worker-side configuration availability |
| Onboarding | Duplicate attachments, commit/publish failures, pending visible on return, zero-table database and large-batch cases |
| Workers | Duplicate delivery, stale worker fencing, crash/retry at stage boundaries, atomic output/checkpoints, terminal failures, no request session reuse |
| Discovery | Views, self/composite relationships, ordered index members, partial scan not treated as deletion |
| Enrichment | Human edits preserved under races, unknown stats not zero, metadata-only prompt/data policy, no fabricated embedding pass |
| Runtime | Catalogue activation behavior, all-process cache refresh, no regression in current chat/SSE/LangGraph contracts |

Mock remote calls for ordinary CRUD tests. Use isolated Oracle integration tests
for Oracle mappings, JSON constraints, locking and migrations; SQLite alone is
not equivalent evidence. Test the worker/service boundary without requiring real
LLM/source connections for every test.

## Migration and task scope

Update actual SQLModel mappings first and start with Alembic autogenerate.
Review generated operations, constraint names and Oracle-specific behavior.
Only on an explicitly authorized isolated/maintenance target validate upgrade ->
downgrade -1 -> upgrade; check schema/data and Alembic check plus a fresh empty
autogenerate. Remove only the empty unapplied verification revision. Preserve
the real migration chain; the early prototype's one-file resets are not a general
instruction to delete application migration history. Oracle DDL is not safely
transactionally reversible; downgrade can destroy values. Follow the existing
API skill's detailed migration policy and report unperformed validation honestly.

Documentation tasks do not authorize source connectivity checks, migrations,
package installs, code scaffolds or operational deployment. Implementation tasks
should remain scoped to their selected backlog item and required contracts.

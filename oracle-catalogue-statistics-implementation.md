# Oracle catalogue: initial statistics implementation

## Objective and boundaries

Implement asynchronous collection of **existing Oracle optimizer statistics** for onboarded Oracle databases. Publish useful table/column statistics into the existing catalogue so the explorer and later LLM description generation can consume them.

Keep this change small. This document covers statistics only, not the full enrichment roadmap.

**In scope**

- Trigger statistics collection after successful structural discovery.
- Read existing, accessible Oracle dictionary statistics; never scan business tables.
- Save table/column statistics in existing `metadata_json` fields.
- Maintain existing metadata statuses and refresh/publication timestamps.
- Expose saved results through existing explorer APIs.
- Add focused tests and update relevant repository guidance.

**Not in scope**

- Row sampling, example values, top values, histogram buckets, mean, median, mode, percentiles or distributions.
- Source `DBMS_STATS` execution, source DDL/DML, privilege grants or optimizer-statistics refresh.
- LLM description generation/regeneration, prompts, embeddings or new description-status fields.
- Beat scheduling, manual refresh endpoints, new job tables, custom orchestration frameworks or job history.
- Elasticsearch/Neo4j, chat runtime integration, broad UI redesign, deployment or branch merging.

Future descriptions must run after the statistics attempt finishes, including handled partial failures, using available information. Do not implement that future stage or mark descriptions complete in this change.

## 1. Inspect before editing

Read the current repository instructions and catalogue skill. Confirm the current branch and worktree; catalogue work is based on `develop`, but do not switch branches, resolve someone else's merges or overwrite unrelated work automatically.

Trace the actual attach-database endpoint, discovery enqueue function, `oracle.discover_structure` wrapper, discovery service, models and explorer serializers. Verify rather than assume:

- Which models already contain `metadata_status`, `metadata_json`, metadata refresh timestamps and metadata update timestamps.
- The existing run-freshness guard and how stale discovery tasks signal that they did not publish.
- Existing connection resolution, timeout handling, JSON serialization and transaction patterns.
- Existing task registration and queue configuration.

Expected paths below come from the previous catalogue review; adapt to the actual checkout without reorganizing unrelated files.

## 2. Files and responsibility boundaries

| File | Work |
| --- | --- |
| `app/services/catalog/oracle/tasks.py` | Statistics dictionary reads, normalization, per-table publication and status aggregation. Keep background business logic here. |
| `app/tasks/catalog/oracle.py` | Thin named Celery wrapper and discovery-to-statistics handoff. Reuse existing retry conventions. |
| `app/services/catalog/oracle/connection.py` | Reuse existing connection helpers. Change only if a narrowly scoped read-only timeout/connection helper is genuinely missing. |
| `app/services/catalog/oracle/api.py` | Only necessary enqueue integration and saved-result response mapping. No collection SQL or long-running work here. |
| `app/api/v1/catalog/oracle.py` | Normally no new routes; change only if existing response wiring requires it. |
| `app/schemas/catalog/oracle.py` or current equivalent | Expose existing saved JSON/status/timestamps if currently omitted. |
| `app/workers/celery_app.py` | Register/discover the wrapper only if existing task-module registration does not already cover it. No broker/backend replacement. |
| `app/core/config.py` | Reuse existing bounded query timeout; introduce one setting only if needed. |
| `app/db/models.py`, `migrations/versions/` | Only if a required existing-model field is genuinely absent. See migration requirements. |
| Existing catalogue service/task/API tests | Extend with focused statistics cases. |

Keep `services/catalog/oracle/api.py` and `services/catalog/oracle/tasks.py` separate. Do not move statistics implementation into `engines/oracle/onboarding`, route handlers or Celery wrappers. Do not add a generic provider/plugin framework or split the service into many files for this first slice.

## 3. Source statistics to collect

### Table

Read `ALL_TAB_STATISTICS`, restricted to the already-discovered owner/table and table-level rows (`OBJECT_TYPE = 'TABLE'`, null partition/subpartition names). Use global table statistics; do not sum global and partition statistics.

| JSON metric | Oracle source | Interpretation |
| --- | --- | --- |
| `row_count_estimate` | `NUM_ROWS` | Row count at last analysis; not a live count. |
| `average_row_length_bytes` | `AVG_ROW_LEN` | Average stored row length, including overhead. |
| `sample_size` | `SAMPLE_SIZE` | Sample used by Oracle analysis, not a sample taken by this task. |
| `source_analyzed_at` | `LAST_ANALYZED` | Source analysis time. |
| `stale` | `STALE_STATS` | `YES` → true, `NO` → false, absent/unknown → null. |

Ordinary views may have no applicable statistics. Record unavailable, not zero; do not execute the view. Materialized views may have table statistics: consume them when available. Keep temporary/session-specific statistics out of this first shared catalogue collection, recording an unsupported reason rather than mixing session observations.

### Column

Read `ALL_TAB_COL_STATISTICS`, filtered by discovered owner/table. Match exact discovered column names; do not uppercase identifiers blindly or create columns from this result.

| JSON metric | Oracle source / rule |
| --- | --- |
| `distinct_count_estimate` | `NUM_DISTINCT` |
| `null_count_estimate` | `NUM_NULLS` |
| `null_percentage_estimate` | Derive only when compatible table/column statistics are available; rules below. |
| `low_value`, `high_value` | Decode `LOW_VALUE`/`HIGH_VALUE` only for explicitly supported datatypes. These are optimizer bounds, not guaranteed current exact extrema. |
| `average_length_bytes` | `AVG_COL_LEN`; bytes, not characters. |
| `sample_size` | `SAMPLE_SIZE` |
| `source_analyzed_at` | `LAST_ANALYZED` |

No need to collect histogram details in this slice. Never infer a primary/unique key from a high distinct count; structural constraints remain authoritative.

### Null percentage

- Use `100 * column_null_count / table_row_count` only with a positive table count, non-null counts, compatible global scope and matching source analysis timestamps for this conservative first implementation.
- If freshness/scope differs, the denominator is zero, or counts are inconsistent, store null with a short reason. Do not silently clamp invalid estimates into 0–100.
- A zero-row table produces an undefined percentage, not 0% by invention.
- Use a documented display precision, for example two decimal places.

### Bounds and serialization

- Use documented, tested Oracle datatype conversion mechanisms or existing verified project helpers. Do not guess the RAW encoding or expose hex bytes as user-facing values.
- Support NUMBER and DATE first if correctly decoded and verified. Add other numeric/timestamp/string types only with focused tests; otherwise leave bounds null with `unsupported_bounds_type`.
- String bounds are potentially sensitive and may be truncated/collation-dependent: omit string bounds in the initial implementation. No raw values in logs or task results.
- Preserve numeric precision through the existing JSON serialization convention; do not blindly cast Oracle numbers to binary floats. Document representation of high-precision values.
- Oracle `DATE`/plain `TIMESTAMP` does not identify a timezone. Do not append `Z` to source analysis times or source values without a verified timezone conversion. Application collection timestamps follow the repository's existing UTC convention.

## 4. JSON contract and persistence

Own a small `statistics` object inside existing `metadata_json`. Preserve unrelated keys. No dedicated columns for individual metrics, no history/run tables, and no raw dictionary dump.

Illustrative table payload (field names may be aligned with an existing consistent contract):

```json
{
  "statistics": {
    "source": "oracle_optimizer",
    "availability": "available",
    "collected_at": "2026-10-26T08:00:00Z",
    "source_analyzed_at": "2026-10-25T02:00:00",
    "stale": false,
    "sample_size": 100000,
    "row_count_estimate": 1000000,
    "average_row_length_bytes": 180
  }
}
```

Illustrative column payload:

```json
{
  "statistics": {
    "source": "oracle_optimizer",
    "availability": "available",
    "collected_at": "2026-10-26T08:00:00Z",
    "source_analyzed_at": "2026-10-25T02:00:00",
    "sample_size": 100000,
    "distinct_count_estimate": 12,
    "null_count_estimate": 8000,
    "null_percentage_estimate": 0.8,
    "average_length_bytes": 8,
    "low_value": null,
    "high_value": null,
    "limitations": ["unsupported_bounds_type"]
  }
}
```

Use simple availability values: `available`, `partial`, `unavailable`. Short reason codes belong in JSON; reuse repository conventions where present. This is data completeness, distinct from task execution status.

- Successful dictionary read with no statistics: publish `unavailable` and a reason such as `not_analyzed` or `not_applicable`.
- Unsupported bounds alone: publish other available metrics with a limitation; do not fail the whole table.
- Missing numbers are null, not zero.
- A failed refresh preserves the last successfully saved statistics. Its old `collected_at` and current failed metadata status make the distinction visible.
- A successful read that confirms statistics are now absent replaces the owned statistics object with unavailable; do not leave old values looking current.
- Assign an updated JSON object using the project's ORM change-tracking pattern. Ensure changes persist; nested in-place mutation may not be tracked.
- Commit one table's table/column result publication atomically. Do not hold the application DB transaction open while querying the source.
- Do not change descriptions, keys, indexes, entity IDs or structural readiness.

## 5. Task flow and trigger

### Intended chronology

1. Existing API commits the attached database and enqueues structural discovery, returning promptly.
2. Discovery uses its current statuses and freshness protection.
3. Only successful, current structural publication triggers statistics collection.
4. Statistics task marks database metadata `in_progress`, then processes tables sequentially.
5. Save each table and its columns, updating their existing metadata statuses where present.
6. Finalize database metadata status from the attempted tables.

Use one named task, for example `oracle.collect_statistics`, backed by a plain task-service method. Pass the database ID and existing run/publication token, not credentials, connections, sessions, model objects or large payloads. Continue with the existing configured broker/backend.

Use the existing enqueue style. A standard Celery chain is acceptable only if it handles discovery's current no-op/stale-return behavior correctly. Otherwise a narrow post-publication enqueue in the discovery wrapper is simpler. Choose one mechanism, never both.

Important handoff behavior:

- Failed discovery must not enqueue statistics.
- A stale/duplicate discovery that did not publish must not launch a new statistics run merely because it returned normally.
- Enqueue failure after successful schema publication must not relabel schema discovery as failed or erase the tree. Record metadata failure using existing error conventions and report the handoff failure.
- Preserve existing run-freshness checks before status writes and publication so obsolete work cannot overwrite newer results.
- Do not use synchronous `.get()` waits inside Celery workers.
- Do not introduce chords, per-column tasks, a new dispatcher, custom leases or a custom job framework.

Process the database's discovered tables sequentially for this slice. Read column statistics in a table-level query rather than querying separately for every column. Use bounded cursor fetching; close source resources reliably. Reuse read-only connection resolution and allowlist rules.

## 6. Status and timestamp semantics

Reuse the existing enum values: `not_started`, `in_progress`, `pass`, `fail` (verify stored values in code).

| Event | Status/action |
| --- | --- |
| Accepted/enqueued statistics request | Record metadata refresh trigger time; queued state remains `not_started`. |
| Worker starts | Database metadata `in_progress`. |
| Table processing starts | Table and supported existing column metadata statuses `in_progress`. |
| Successful collection/publication, including unavailable source statistics | Relevant metadata statuses `pass`; JSON records completeness/limitations. |
| Actual collection/publication failure | Relevant status `fail`; preserve previous successful statistics. |
| All tables attempted, no actual failures | Database metadata `pass`. |
| All tables attempted, one or more actual failures | Database metadata `fail`; successful table results remain accessible. |

`pass` means the collection attempt completed correctly, not that every possible metric exists. Stale Oracle statistics remain publishable with `stale: true`.

- `metadata_refreshed_at` (or actual model equivalent): accepted trigger time, unchanged across retries of that run.
- `metadata_updated_at` (or equivalent): last successful publication, not a heartbeat or failure time.
- Advance table successful-publication times where present. Advance database successful-publication time only when its overall collection succeeds; partial successes retain their own table/JSON times.
- Do not add timestamps to every model merely for symmetry. Reuse existing fields and JSON collection time.
- Preserve any existing column metadata statuses; do not assume they exist. If absent, report that gap and use table status plus per-column JSON availability for this slice rather than silently expanding the model.

Expected table-specific permission/query failures should not stop unrelated tables. Retry genuinely transient connection failures using existing bounded Celery conventions. Unexpected defects must remain failures, not be swallowed as success. Final failure handling must not leave the database indefinitely `in_progress` after normal retry exhaustion. Hard worker crashes retain the existing worker-delivery limitations; do not build a recovery framework in this feature.

## 7. Safety and performance

- Query dictionary views only. No `SELECT` from business tables/views, `COUNT(*)`, `DISTINCT`, `ORDER BY DBMS_RANDOM`, full-table profiling or source statistics gathering.
- Bind owner/table names as dictionary predicate values. Do not interpolate untrusted identifiers.
- Filter to catalogue scope. Do not accidentally ingest every schema accessible to the credential.
- Enforce a source-call timeout using existing helpers; do not rely only on a Celery task time limit.
- Limit concurrency by keeping this first implementation sequential per database. Do not expand the worker pool or broker settings.
- Separate source connection lifetime from application database session lifetime.
- Log IDs, stage and sanitized error codes, not connection strings, credentials or column bound values.
- No external data/LLM transfer in this slice.

## 8. API and UI expectations

No new public statistics collection endpoint is required. Onboarding is the trigger; a later manual-refresh feature can reuse this task service.

Existing database/table/column reads should return saved status/timestamps/JSON. They must never query the source or enqueue work simply because someone opens the explorer.

Structural discovery still controls explorer availability. Metadata collection does not hide a successfully published explorer. Poll existing saved database state while metadata is pending/running; do not require a Celery task ID for initial statistics readiness.

If the current UI already renders metadata JSON, reuse it. Any later display should label counts/bounds as estimates and unavailable values as unknown, not zero. Avoid implementing new editing locks or description-generation behavior until the LLM slice is implemented. Existing description editing and unsaved-change handling must continue to work.

## 9. Models and Alembic

Expected outcome: **no schema migration**, because statistics use existing JSON/status fields. Verify this against current models.

If a necessary field really is missing, report the minimal gap before expanding scope. Any approved schema change must begin in SQLModel and use Alembic autogeneration. Review generated operations and explain any manual corrections needed. Do not rewrite, remove or merge existing migration history as part of this feature.

For any new migration, test upgrade → downgrade to its immediate parent → upgrade in an isolated test database, preserving previous schema/data. Verify no model drift afterward. SQLite tests are not proof of Oracle compatibility. Live migrations require an explicitly confirmed target and authorization; do not infer the target from an old environment note. Never downgrade to base, seed/reset existing tables or alter checkpoint tables.

## 10. Tests and acceptance criteria

Add focused coverage using fixtures/mocked dictionary results; no source business data is required.

### Collection and normalization

- Table/column statistics present, absent, stale and partially populated.
- Null versus zero, zero-row table, inconsistent counts and mismatched analysis times.
- Global versus partition statistics; no double-counting.
- Ordinary views and unsupported/session-scoped objects do not trigger scans.
- Exact mixed-case/quoted names correctly match discovered entities.
- Supported bounds conversion and unsupported conversion fallback.
- Decimal precision, byte-length naming and timezone-less source timestamps.
- Query parameters and dictionary-only SQL restrictions.

### Persistence and tasks

- Successful discovery schedules one handoff per normal execution; failed/stale discovery schedules none.
- Broker handoff failure preserves successful structural publication.
- Correct queued/running/terminal status and timestamp transitions.
- Successful tables remain saved when another table fails.
- Last successful statistics survive a failed refresh; successful unavailable reads replace old statistics.
- Repeated delivery is safe and does not duplicate entities; obsolete run cannot publish.
- Existing descriptions and unrelated metadata JSON keys remain unchanged.
- Task retry exhaustion records failure; normal partial failure completes with a compact summary.
- Source reads do not hold the application DB transaction open.
- JSON updates really persist after reloading the entity.

### API regression

- Saved statistics/statuses appear through existing explorer reads.
- Read routes do not perform source queries or enqueue tasks.
- Existing API authentication, datasource attachment and description editing remain unchanged.
- Run the affected catalogue/discovery regression tests using the existing venv.

Do not claim completion from mocked tests alone: clearly distinguish unit tests, broker/worker integration tests and any authorized live Oracle dictionary validation actually performed.

## 11. Implementation order and final report

1. Briefly report verified paths, existing model fields and the smallest proposed diff.
2. Implement dictionary normalization/publication helpers and tests.
3. Add the thin Celery wrapper and post-discovery handoff; test status/failure behavior.
4. Adjust existing serializers only as needed; run relevant regression tests.
5. Update current catalogue instructions to record this implemented slice and explicitly retain deferred sampling/LLM work.

At completion, report changed files, collected metrics, status semantics, tests actually run, any model/migration change, and deferred limitations. No unrelated refactoring, commits, pushes or deployment unless separately requested.

## Oracle references

- [Oracle 18c ALL_TAB_STATISTICS](https://docs.oracle.com/en/database/oracle/oracle-database/18/refrn/ALL_TAB_STATISTICS.html)
- [Oracle 18c ALL_TAB_COL_STATISTICS](https://docs.oracle.com/en/database/oracle/oracle-database/18/refrn/ALL_TAB_COL_STATISTICS.html)

These document available dictionary fields, not guarantees that every source has populated or fresh statistics.

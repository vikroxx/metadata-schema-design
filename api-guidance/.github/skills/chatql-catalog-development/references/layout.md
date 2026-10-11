# Catalogue layout and method boundaries

## Target structure

Paths below are relative to the API repository. Add only what the active task
requires; Elasticsearch/Neo4j folders are extension points, not an instruction to
implement them while working on Oracle.

```text
app/
  api/
    router.py
    deps.py
    v1/catalog/
      router.py
      datasource.py
      oracle.py
      elasticsearch.py
      neo4j.py
  schemas/catalog/
    common.py                    # only genuinely shared contracts
    datasource.py
    oracle.py
    elasticsearch.py
    neo4j.py
  services/catalog/
    datasource.py
    jobs.py                       # shared operational persistence, not engine logic
    oracle/
      api.py
      tasks.py
    elasticsearch/
      api.py
      tasks.py
    neo4j/
      api.py
      tasks.py
  tasks/catalog/
    oracle.py
    maintenance.py
    elasticsearch.py
    neo4j.py
  workers/
    celery_app.py
  engines/                       # existing source-engine capabilities
  db/
    models.py
    session.py
  core/
    config.py
```

Use normal package initializers where required. Do not create business classes
named OracleWorker or a second worker service layer. A worker is a deployed
process loading the Celery application and registered task wrappers.

## Ownership

| Component | Owns | Does not own |
| --- | --- | --- |
| HTTP routes | Parameters, dependencies, response models/codes and service calls | SQL queries, transaction orchestration, reusable business logic |
| Service `api.py` | CRUD policy/persistence, validation/discovery orchestration, attach/refresh/retry requests | FastAPI decorators, Request/Response/HTTPException |
| Service `tasks.py` | Discovery persistence, batch work, statistics/enrichment, reconciliation and finalization | Celery decorators, retry exceptions, request-scoped ORM objects |
| Celery wrapper | Registration, retry mapping, invoking service methods, scheduling next stages | Duplicated catalogue SQL/business logic |
| Celery app | Broker/queue/serializer configuration and task registration | Catalogue business methods, import-time network/database work |
| Engine capabilities | Talk to the source technology; reuse existing connectors and processing | Admin routes and application-table CRUD |
| Database layer | SQLModel mappings, engine/session lifecycle | HTTP and Celery orchestration |

## Calls and imports

```text
HTTP route -> service api.py -> SQLModel / engine capability
                           -> Celery wrapper publishing (after commit)

Celery worker -> wrapper -> service tasks.py -> engine capability / SQLModel
```

The API service may import the relevant wrapper to publish after committing its
intent. No `dispatch.py` is needed solely to wrap `.delay()`/`.apply_async()`.
Service `tasks.py` does not import wrappers or service `api.py`. Wrappers import
service `tasks.py`, not service `api.py`. Register task modules through Celery's
configuration/lifecycle without introducing an eager circular import back into
routes. Use clear import aliases such as `oracle_api_service`,
`oracle_task_service`, and `oracle_celery_tasks` when names overlap.

The background service returns small results/work plans; the wrapper handles
Celery-specific continuation scheduling. Persist enough coordination state for
recovery before relying on a follow-up message. A helper file may be extracted
later for demonstrated reuse, not to create an abstract job framework now.

## Method conventions

- Prefer ordinary functions and explicit inputs. No generic repository/base CRUD
  framework or per-model service file is required.
- API CRUD receives the existing `SessionDep` session. Top-level mutation service
  owns commit/rollback; lower helpers query/add/flush but do not close/commit it.
- Reuse the existing app session infrastructure. Background services open their
  own short-lived sessions; do not add a competing engine/provider.
- Return explicit contracts/materialized data within session lifetime. Avoid
  lazy-loading unbounded ORM graphs during response serialization.
- Translate typed service errors at the HTTP boundary. Retry classification is
  explicit; do not catch all exceptions and pretend an operation succeeded.
- Keep ordinary synchronous-driver CRUD synchronous. Preserve existing async
  chat handlers and explicit threadpool boundaries; do not refactor chat here.
- No transaction stays open while waiting for source I/O, LLM calls or another
  task. Use read -> external work -> short conditional write phases.
- Prefix registration remains centralized in `app/api/router.py`; the catalogue
  aggregator composes leaf routers without duplicating prefixes.
- Admin authorization is a dependency using the agreed BFF entitlement contract.
  Do not create a separate admin business package or invent a role header.

Representative API-service methods: `validate_connection`, `discover_databases`,
`attach_database`, `list_databases`, `get_database`, `list_schemas`, `get_schema`,
`list_tables`, `get_table`, `list_columns`, `update_database`, `update_schema`,
`update_table`, `update_column`, `request_refresh`, `retry_ingestion`.

Representative task-service methods: `check_connectivity`, `discover_schema`,
`curate_table_metadata`, `generate_table_descriptions`, `generate_schema_description`,
`generate_database_description`, `finalize_catalogue`. Statistics implementations
are deferred pending datatype requirements. Add `update_column_descriptions`,
`request_description_generation`, `get_generation_result`, `dismiss_generation`
to API service as required. Shared `jobs.py` owns durable job lifecycle/storage.

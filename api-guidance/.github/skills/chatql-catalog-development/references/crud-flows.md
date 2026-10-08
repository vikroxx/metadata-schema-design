# Datasource and Oracle CRUD / UX contracts

## UX requirements

- Admin navigation contains Datasources. Catalogue list can show Oracle,
  Elasticsearch and Neo4j together. Do not add an audit-history screen.
- Datasource creation is one page: engine, name and description. Name/engine are
  immutable afterward; description edits inline. No dedicated edit screen.
- Oracle datasource overview lists multiple databases, each with independent
  readiness. Overview counts are databases | schemas | tables; keep views
  separately identifiable where shown. Use catalogue-derived counts.
- Add database is connection reference -> select exact database -> review ->
  create and start. Review shows datasource name, engine, selected database,
  reference and background work. Cancel before submission creates no database;
  it does not delete an already-created datasource. No chat-availability step.
- Explorer is datasource -> database -> schema/user -> table/view. Schema/user
  is one level backed by OracleSchema, not a new user-management resource.
- Database and schema selections show editable descriptions, dates and available
  metadata/counts. Do not invent statistics absent from the actual models.
- Table/view selection has details and columns tabs. Details edit description,
  alias and grain. Column cards display type, ordinal, nullable/PK/index facts,
  statistics and dates; only description edits in the approved column card.
- Initial in-progress database displays loader/status/timestamps instead of an
  incomplete drill-down. Other ready databases remain usable.
- More metadata expands inline; indexes and incoming/outgoing relationships can
  load lazily. Composite relationship pairs preserve ordering and direction;
  self-referencing relationships are valid.

## Proposed route contract

All paths in this table are relative to `/api/v1/catalog`. These new contracts
must be finalized against current routes/callers before implementation. Do not
automatically rename old runtime or ingestion endpoints.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/datasource` | Paginated mixed-engine list with filters/counts/status |
| POST | `/datasource` | Create name, engine, description |
| GET | `/datasource/{datasource_id}` | Header/description/aggregate counts/status |
| PATCH | `/datasource/{datasource_id}` | Description only |
| POST | `/oracle/connections/validate` | Authorized reference, connectivity and metadata-access checks |
| POST | `/oracle/connections/discover` | Exact accessible database choices and already-attached flags |
| POST | `/oracle/databases` | Attach chosen database and record onboarding intent |
| GET | `/oracle/databases?datasource_id=...` | Attached database cards and explorer roots |
| GET | `/oracle/databases/{database_id}` | Description, reference, dates, states and counts |
| PATCH | `/oracle/databases/{database_id}` | Description only initially |
| GET | `/oracle/databases/{database_id}/status` | Lightweight current-operation polling |
| POST | `/oracle/databases/{database_id}/refresh` | Request fresh metadata collection |
| POST | `/oracle/databases/{database_id}/retry` | Retry a failed current operation |
| GET | `/oracle/databases/{database_id}/schemas` | Paginated explorer children |
| GET | `/oracle/schemas/{schema_id}` | Description, states and derived counts |
| PATCH | `/oracle/schemas/{schema_id}` | Description only |
| GET | `/oracle/schemas/{schema_id}/tables` | Tables/views, search/type filters |
| GET | `/oracle/tables/{table_id}` | Table/view details and metadata |
| PATCH | `/oracle/tables/{table_id}` | Description, alias and grain |
| GET | `/oracle/tables/{table_id}/columns` | Paginated/searchable/filterable column cards |
| PATCH | `/oracle/columns/{column_id}` | One column description |
| GET | `/oracle/tables/{table_id}/indexes` | Index metadata and ordered membership |
| GET | `/oracle/tables/{table_id}/relationships` | Incoming/outgoing relationships and ordered pairs |

Views reuse the table endpoints and a type discriminator. Schemas/tables/columns
are discovered, not manually created by public CRUD routes. No public writes to
arbitrary `metadata_json`, generated status, source data types or physical keys.
Do not add hard-delete/deactivate endpoints until retention, running jobs and
thread behavior are agreed.

## Onboarding semantics

1. Validate request: `datasource_id`, `connection_ref` (maps to `env_var` if the
   actual model retains that name). Verify datasource existence/engine/access.
2. Resolve only allowlisted/authorized Oracle configuration. An arbitrary process
   environment-variable lookup is not an authorization model. Never return its
   value, password, full DSN or credential-bearing exception.
3. Discover with that reference and datasource context. Return exact names plus
   an unambiguous server-validated selection key. One connection may expose only
   one service/PDB; do not assume server-wide database enumeration or unrestricted
   switching between databases. Selection identity/duplicate keys need agreement.
4. Final submission: `datasource_id`, `connection_ref`, `selected_database_key`.
   Revalidate permission and target binding. A prior UI validation is not proof
   that the choice or permission is still valid. Persist attachment and pending
   intent together under duplicate protection; workers recheck availability.
5. Proposed response: 202 with database ID, current state and status URL after
   durable acceptance. Do not claim a worker has started because a row exists.
   Define the dispatch-failure/recovery contract before returning accepted.
6. Repeated create requests must not create duplicate attachments. Distinguish
   an intentional retry from adding another database with the same display name.

Bound validation/discovery calls with source timeouts. Start with synchronous
bounded request execution; make discovery asynchronous only if measured duration
requires a revised contract. Do not hold the application DB transaction open
across the remote operation.

## API schemas

Use explicit Pydantic API models consistent with the current repo; SQLModel
`table=True` mappings stay in `app/db/models.py`. No direct serialization of every
ORM relationship. Do not invent all schemas for symmetry; add those in use.

| File | Suggested schemas |
| --- | --- |
| `schemas/catalog/datasource.py` | DatasourceCreate, DatasourceUpdate, DatasourceSummary, DatasourceDetail |
| `schemas/catalog/oracle.py` | OracleConnectionValidateRequest, OracleConnectionValidationResult, OracleDatabaseDiscoveryRequest, OracleDatabaseCandidate, OracleDatabaseCreate, OracleOperationAccepted |
| Same Oracle file | OracleDatabaseSummary/Detail/Update/Status, OracleSchemaSummary/Detail/Update, OracleTableSummary/Detail/Update, OracleColumnRead/Update, OracleIndexRead, OracleRelationshipRead |
| `schemas/catalog/common.py` | Shared pagination or processing-summary contracts only when genuinely reused |

- PATCH uses `exclude_unset`: omitted unchanged; null clears nullable fields
  only. Reject unknown and write-protected fields. Validate lengths/types against
  actual mappings rather than guessing new storage limits.
- Return stored JSON as objects, not CLOB strings. Missing statistics are null /
  not collected, not zero; preserve sample/approximation/freshness meaning.
- IDs/ownership/source names/type/status/timestamps are not mass assignable.
- Detail responses include parent IDs/breadcrumbs. All child access resolves
  datasource ancestry; short URLs do not bypass authorization.
- Stable bounded pagination and allowlisted sorts/filters. Column cards include
  needed PK/index/statistics facts without an N+1 request per column. If name or
  description search touches Oracle CLOBs, verify an Oracle-compatible query.
- Define conflict handling for concurrent edits (conditional update/ETag or
  equivalent); no silent lost updates. Do not add a version-history system.
- Use timezone-explicit timestamp serialization and preserve `_at` naming.

Proposed HTTP conventions: create datasource 201; accepted background operation
202; successful reads/updates 200; inaccessible/missing resources follow existing
404 policy; insufficient management permission 403; invalid request 422; duplicate
attachment, already-running work or edit conflict 409. Refine connectivity error
codes with existing handlers; never expose raw driver errors.

## Engine extension boundary

Elasticsearch: datasource -> target only in explorer, target/fields tabs, field
cards and description updates; preserve searchable multi-field/runtime/parent
attributes outside opaque metadata JSON. No cluster entity requested.
Neo4j: database attachment, label/relationship-type/property catalogue and the
approved graph layouts. Use identical service-folder convention, but do not copy
Oracle database discovery, statistics or route contracts without engine review.

# Metadata Administration — Implementation Stories

Proposed backlog for the approved Oracle, Elasticsearch and Neo4j admin UX. IDs below are planning references, not Jira issue keys. Query-library work is excluded.

## Backend / API Enabler Tasks

| ID | Story / task | Scope | Depends on |
| --- | --- | --- | --- |
| A1 | Catalogue API foundation and admin authorization | Establish catalogue API contracts, permission checks, pagination and safe error responses. | — |
| A2 | Datasource management APIs | Create and list mixed-engine datasources; return details, source counts and aggregate status; update descriptions while keeping name and engine immutable. | A1 |
| A3 | Metadata background-worker foundation | Set up Celery execution, worker-owned database sessions, bounded retries/timeouts, duplicate-submission protection, dispatch-failure recovery and current progress/status reporting. | A1 |
| A4 | Oracle connection validation and database discovery | Validate an authorized environment reference and Oracle access; return exact selectable database/service identities supported by that configuration without exposing secrets. | A1 |
| A5 | Oracle database onboarding and metadata collection | Attach multiple databases to a datasource; collect schemas/users, tables/views, columns, keys, relationships and indexes; expose pending/in-progress status and prevent duplicate attachments. | A2, A3, A4 |
| A6 | Oracle description enrichment and statistics | Generate supported entity descriptions and agreed statistics in table-level or bounded batches; preserve manual edits and finalize readiness. | A5 |
| A7 | Oracle explorer and editing APIs | Serve database → schema/user → table/view navigation, descriptions, table metadata and column cards; support description updates, pagination and parent-child validation. | A5 |
| A8 | Elasticsearch connection validation and target discovery | Validate an authorized environment reference and Elasticsearch access; list exact accessible index, alias and data-stream names with target kinds. | A1 |
| A9 | Elasticsearch target onboarding and metadata collection | Attach targets; collect target metadata and field mappings, including parent relationships, multi-fields and runtime fields; handle mapping differences across backing indexes. | A2, A3, A8 |
| A10 | Elasticsearch description enrichment and statistics | Generate target/field descriptions and agreed statistics in bounded batches; identify approximate/sample-based results, preserve manual edits and finalize readiness. | A9 |
| A11 | Elasticsearch explorer and editing APIs | Serve datasource → target navigation, target details and field cards; support searchable field attributes, descriptions, metadata/statistics and individual updates. | A9 |
| A12 | Neo4j connection validation and database discovery | Validate an authorized environment reference and Neo4j access; list accessible databases and return safe connectivity/permission failures. | A1 |
| A13 | Neo4j database onboarding and metadata collection | Attach databases; collect supported labels, relationship types, properties, relationship patterns, indexes and constraints. | A2, A3, A12 |
| A14 | Neo4j description enrichment and statistics | Generate entity/property descriptions and agreed graph statistics in bounded batches; preserve manual edits and finalize readiness. | A13 |
| A15 | Neo4j explorer and editing APIs | Serve the approved graph explorer, entity details and property cards; expose patterns, indexes and constraints; support description updates. | A13 |
| A16 | Metadata refresh, retry and reconciliation | Support engine-specific refresh and failed-work retry; prevent overlapping jobs; reconcile missing/changed entities under an agreed policy; preserve curated descriptions and expose current status. | A3, A5, A9, A13; deliver per engine |
| A17 | Persisted catalogue integration with chat runtime | Make attached sources and saved metadata available to existing chat workflows; refresh affected runtime caches across workers and protect admin-managed fields from seed overwrites. | Relevant engine onboarding, enrichment and explorer tasks; deliver per engine |

## UI Stories

| ID | Story | Scope | Backend dependency |
| --- | --- | --- | --- |
| U1 | View and manage datasources | Datasources-only admin navigation; mixed Oracle/Elasticsearch/Neo4j listing; single-page creation; inline description editing; immutable name/engine; engine-specific counts and aggregate status. | A1, A2 |
| U2 | Add an Oracle database | Environment-reference validation → exact database selection → review → create and start, with cancel; review shows datasource, engine, selected database and background work; allow adding databases to existing datasources. | A4, A5 |
| U3 | Browse and curate Oracle metadata | Expandable datasource → database → schema/user → table/view explorer; editable database/schema descriptions; table details and columns tabs with editable column cards; loader/status/timestamps for in-progress databases. | A6, A7 |
| U4 | Add an Elasticsearch target | Environment-reference validation → target selection → review → create and start, with cancel; show attached targets and their individual statuses; allow adding targets to existing datasources. | A8, A9 |
| U5 | Browse and curate Elasticsearch metadata | Two-level datasource → target explorer; target details and fields tabs; field cards with attributes, editable descriptions, metadata/statistics and individual update actions. | A10, A11 |
| U6 | Add a Neo4j database | Environment-reference validation → database selection → review → create and start, with cancel; show attached databases and their individual statuses; allow adding databases to existing datasources. | A12, A13 |
| U7 | Browse and curate Neo4j metadata | Approved Neo4j explorer and entity/property layouts; inline description editing; display supported relationship patterns, indexes, constraints and statistics. | A14, A15 |
| U8 | Monitor onboarding and recover failures | Poll current progress; show pending/in-progress/ready/failed states; expose authorized retry/refresh actions; distinguish failed sources from other ready sources in the same datasource. | A3, A16 |

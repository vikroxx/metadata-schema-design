# Elasticsearch catalogue implementation guide

Date: 26 October 2026

## 1. Delivery scope

Implement Elasticsearch datasource onboarding, asynchronous structural discovery, saved-target exploration and manual description editing. Use the existing catalogue architecture and the same Celery workers as Oracle. Rename the shared application queue to **`chatql`**; do not introduce an Elasticsearch-specific queue.

This feature does not depend on the unimplemented Oracle statistics feature.

### Included

- Enable Elasticsearch datasource creation alongside Oracle.
- Validate approved server-side connection environment-variable references.
- Discover accessible indices, data streams and aliases.
- Attach one selected target per submission and enqueue structural discovery.
- Capture mappings, field capabilities and necessary target configuration.
- Persist targets and fields using the existing SQLModels.
- Expose saved structure and editable descriptions through catalogue APIs/BFF/UI.
- Preserve Oracle behavior while updating shared queue configuration.
- Add required model-derived migration, focused tests and repository guidance.

### Excluded

- Document searches, document counts, statistics, aggregations and sampling.
- LLM descriptions/regeneration, embeddings and query-library work.
- Creating/updating/deleting resources or mappings in Elasticsearch.
- Cluster entities, backing-index entities, relationship tables or job tables.
- Beat scheduling, manual refresh endpoints, target deletion and elaborate recovery frameworks.
- Automatic activation of the newly onboarded datasource in the chat runtime.
- Neo4j onboarding, unrelated Oracle refactors, branch merging or deployment execution.

An attached target is a catalogue entry for an existing resource. It is not a newly created Elasticsearch index.

## 2. Evidence and required current-code review

The existing design models contain `ElasticsearchTarget` and `ElasticsearchField`. The previously reviewed Oracle application uses separate API services, task services, connection helpers and thin Celery task wrappers. These are starting points, not permission to assume the current application checkout is identical.

**Review completed through KVM:** Copilot inspected API `develop` at `9f1e410` and UI `develop` at `df60ba7`, without checkout or edits. Its Git output showed a clean API checkout, with HEAD and local develop both at `9f1e4103864793e863947e16d2c9aae6d4dd33df`. The deployment worktree was on `stage-qa` and was not switched. The findings below are Copilot's source review, read from its response; they are not runtime tests or database verification.

| Area | Current-code finding | Implementation consequence |
| --- | --- | --- |
| Models | `app/db/models.py` contains ES target/field models (lines 573–735) and target enum (98–104). Neither ES model has separate structural discovery status/trigger/success timestamps; Oracle's pattern is at 245–310. | Extend existing target model rather than creating new tables. Confirm each proposed missing field before adding it. |
| Migration | ES tables already exist in `migrations/versions/86dee00e5f9c_initial_app_schema.py` (56–168). | Do not create ES tables again. A complete revision-graph/head audit is still required before autogeneration; the review did not establish current heads or any applied DB revision. |
| Connection/runtime | Existing `ES_INDICES_N` and `ES_INDEX_*` configuration provides per-index arrays including label, URL, API key, index name, metadata key and SSL verification. The existing client uses `requests` with API-key auth and 5-second connect / 15-second read timeouts. | Reuse appropriate transport conventions, not a guessed official-client dependency. Existing array configuration is not yet the new catalogue per-reference contract. |
| Metadata source | Existing ES runtime reads JSON files under `ES_METADATA_DIR`; it does not discover mappings at runtime. | Add live structural collection in catalogue services; do not redirect or replace chat runtime ingestion. |
| API | `app/api/v1/catalog/router.py` includes datasource and Oracle routes only. Legacy ES routes/service expose in-process ingest/status/metadata, not persisted target/field CRUD or explorer. | Add engine-specific catalogue routes; retain legacy behavior. |
| UI | Admin proxy `proxy.ts` currently allows Oracle catalogue routes only; `DatasourceDetail.tsx` loads Oracle databases. `ElasticSchemaBrowser.tsx` is a separate legacy browser, not the persisted catalogue explorer. | Extend the existing proxy and shared detail/onboarding path; build the two-level target explorer without replacing the chat browser. Resolve full helper paths before editing. |
| Celery | `oracle.discover_structure` explicitly targets `catalog.oracle`. That is also the default and only declared queue/route; only the Oracle task module is included. | Rename all those references to `chatql` and register the ES wrapper. |
| Worker deployment | App import target is `app.workers.celery_app:app`. Review found no worker launch command in API Dockerfile/Jenkinsfile or the currently inspected deployment manifests; Dockerfile starts Uvicorn only. | Do not assume a deployed worker exists. Locate any separate worker branch/configuration before changing startup settings; do not replace the API command with a worker command. |

Source citations in Copilot's review included ES `config.py:11–29`, `client.py:12–56`, `metadata.py:26–78`, `app/datasources/es/service.py:17–104`, `app/tasks/catalog/oracle.py:5–45`, and `app/workers/celery_app.py:15–16,30–34,91–98`. Full ES helper and UI proxy paths still need resolving in the checkout. Do not interpret this document's proposed file names as implemented code.

**Coordinate with existing work before implementation:** the currently visible Elasticsearch Jira work reports validation, discovery, index creation and GET/POST/PUT work already implemented on 23 October. This is a colleague's progress report, not verification that those changes are merged into `develop`. Find that implementation branch/PR and inspect its diff first. Reconcile its routes, DTOs and services with this guide; extend or correct existing work instead of creating duplicate endpoints or migrations. In particular, determine whether “index creation” means attaching a catalogue target (in scope) or creating a source Elasticsearch index (out of scope). Do not change or merge that branch as part of the initial review.

Before editing, read applicable repository instructions and produce a short inventory:

| Inspect | Record |
| --- | --- |
| API and UI Git state | Branch/ref, commit and unrelated working-tree changes. Inspect `develop` without disturbing other merge work. |
| SQLModels | Actual target/field columns, constraints, relationships, JSON types and enum values. |
| Migration files | Revision that created ES tables, existing structural-status migrations, all current heads and parent graph. |
| Oracle catalogue | Attach flow, enqueue result, stale-task protection, publication transaction and explorer serialization. |
| ES runtime code | Existing client factory, installed client version, supported server version, TLS/auth configuration and lifecycle. Do not expose `.env` values. |
| Celery | Default queue, explicit routes, decorator/enqueue overrides, imports and worker startup arguments. |
| UI/BFF | Engine restrictions, shared types/client, proxy route allowlist, onboarding components, editing state and navigation guards. |
| Deployment configuration | Exact worker template/value files containing queue arguments and task registration assumptions. Read only initially. |

Return findings even if a tool fails; label unverified details. Do not create subagents, modify code or execute migrations just to perform this review.

Current database revision is not the same as the source migration head. Obtain applied revisions only against a separately authorized, identified database. Do not run `alembic current` against an assumed `.env` target during this source review.

## 3. Design decisions and limits

### Reuse

- Datasource CRUD remains engine-agnostic.
- Connections, resource discovery and field normalization are engine-specific.
- Admin shell, inline description editors, status controls and dirty-navigation behavior should be reused where practical.
- Celery handles delivery/retries; entity status fields are the UI's initial-discovery state.
- Only primary selection/filter criteria belong in scalar model columns. Extra mapping details belong in curated JSON.

### Baseline choices for the first slice

- Use the actual Elasticsearch target name; do not automatically add an Oracle-style business-label column.
- Keep datasource name/engine and attached target identity immutable.
- Keep the existing `(datasource_id, name)` uniqueness if that is the live model. This explicitly prevents same-named resources from different connections within one datasource. Report a requirement to relax this rather than silently changing its scope.
- Use `index`, `data_stream`, `alias` as target types, matching the existing enum.
- Attach exact named resources, not arbitrary wildcard expressions or cross-cluster expressions.
- Exclude hidden/system resources and closed indices by default. Data-stream backing indices are not separate onboarding choices.
- Store no cluster entity. Safe connection identity information can live in the target's structural JSON when available.
- Persist refresh preferences using the existing hours convention: Off/null, 24, 168, 720. Do not claim a scheduler exists until it is implemented.

If the user explicitly chooses different label/uniqueness behavior later, update this contract before implementation.

## 4. End-to-end flow

```text
Create datasource (Elasticsearch, name, description)
    -> immediately visible with 0 Index
Add target
    -> enter approved environment-reference name
    -> validate configuration/connectivity
    -> list accessible target names and types
    -> select one target
    -> review and choose refresh preference
    -> save target in application DB
    -> enqueue elastic.discover_structure on chatql
    -> return to datasource details immediately
Worker
    -> revalidate target and connection
    -> read mappings and capabilities
    -> normalize structure
    -> publish target/fields atomically
    -> mark structure ready
Explorer
    -> read saved catalogue only
    -> edit descriptions locally in catalogue
```

No document/statistics/LLM job follows this task in this release slice. Do not enqueue placeholders for unimplemented stages.

## 5. API files and responsibilities

All paths below are relative to `dvh-chatql-api`. Existing names must be verified; proposed new modules are explicitly identified.

| File | Required responsibility |
| --- | --- |
| `app/api/v1/catalog/router.py` | Include the new elastic catalogue router under existing authentication. |
| `app/api/v1/catalog/elastic.py` — new | Thin endpoint functions: request/dependency validation, service calls, response/status mapping. No Elasticsearch calls or ORM orchestration directly in handlers. |
| `app/schemas/catalog/elastic.py` — new | Explicit request/response DTOs for validation, candidate selection, attachment, saved details, fields and description edits. Reject unexpected writable fields. |
| `app/services/catalog/elastic/api.py` — new | Validate parent datasource, orchestrate onboarding probes, enforce duplicates, persist attachment, enqueue after commit, saved reads and description updates. |
| `app/services/catalog/elastic/connection.py` — new | Resolve allowlisted reference; build/reuse ES client safely; bounded read-only resolution/mapping/capability calls; sanitized errors; return normalized input structures. |
| `app/services/catalog/elastic/tasks.py` — new | Background discovery orchestration, mapping traversal/merge, status transitions and atomic catalogue publication. Plain callable methods, no route objects. |
| `app/services/catalog/elastic/__init__.py` — new | Minimal package initialization; no connections or task execution at import. |
| `app/tasks/catalog/elastic.py` — new | Thin named Celery wrapper around task service; bounded retries and final error handling. |
| `app/services/catalog/datasource.py` | Permit ES datasource creation; count active targets grouped by type. No source connections on list/detail. |
| Datasource request/response schema module | Extend supported engine validation and count response while retaining Oracle behavior. |
| `app/db/models.py` | Add only missing target structural status/timestamps; preserve existing field models. |
| `app/core/config.py` | Add an ES catalogue connection-reference allowlist and only genuinely missing bounded timeout/limit settings. |
| `app/workers/celery_app.py` | Register ES task module, use shared `chatql` queue, retain existing broker/backend. |
| Existing Oracle task/enqueue module | Remove or replace explicit old queue overrides only; preserve task name and behavior. |
| `requirements.txt` / existing dependency lock | Change only if existing installed ES client cannot support required APIs. Avoid unrequested package upgrades. |
| Existing catalogue tests and new ES counterparts | Test contracts, normalization, transactions, queue routing and regressions. |

Do not place new catalogue business logic in `app/engines/elasticsearch` or `app/datasources/es/service.py`. Those belong to existing chat/runtime behavior. A proven, side-effect-free ES client helper may be reused without bringing startup ingestion or chat graphs into catalogue discovery.

Do not collapse API and task services. Do not add `api_service.py`, `tasks_service.py`, a dispatcher framework or a generic engine-provider hierarchy.

## 6. Connection and resource discovery

### Environment reference

The browser submits a reference name, never a connection URL, username, password or API key. Introduce an allowlist following the Oracle convention, for example `CATALOG_ELASTIC_CONNECTION_REFS`, after checking current naming standards.

The server:

1. Validates reference syntax and exact allowlist membership.
2. Resolves the reference without exposing its value.
3. Parses the documented server-side configuration format.
4. Uses existing TLS/auth/client conventions with certificate validation enabled.
5. Makes a bounded metadata request and returns safe success/failure details.

The reviewed runtime uses `ES_INDICES_N` / `ES_INDEX_*` arrays. **Do not present those arrays as an already-implemented catalogue reference format.** Define one compact per-connection reference format for catalogue validation and document it with placeholders before implementing it. It must support discovery of multiple resources, rather than assume an index is embedded in the connection. Reuse existing transport/auth/TLS conventions where suitable, without changing the legacy arrays. Avoid several competing formats. API and worker processes need the same approved configuration.

Changing the reference in the UI clears previous validation, candidates and selection. No secrets or raw transport exceptions appear in browser responses, logs, task arguments or test fixtures.

### Listing

Use Elasticsearch's structured resolve-index API where the supported server version permits it. Return exact names, target types and already-attached indicators. Do not use human-oriented CAT output as the application contract.

- Query only allowed visible scope; handle authorization errors distinctly from an empty list.
- Hide system/hidden/closed resources by default and avoid backing-index duplicates.
- Never convert a partial/unauthorized response into a successful complete inventory.
- Use bounded requests; report unsupported server APIs rather than silently treating the cluster as empty.
- Validate access to required mappings and field capabilities, not just a successful ping.
- Required source privileges must match the supported version's APIs. Do not request write/admin privileges or grant privileges programmatically.

### Attachment

Re-resolve the exact selected resource and type before saving; do not trust a stale browser candidate. Reject a wildcard, wrong engine, invalid parent, duplicate or vanished resource safely.

Persist first, then enqueue. Follow the existing Oracle accepted-response and enqueue-error convention. If enqueue fails after commit, return/report the saved target and failed start without encouraging another insert. Never mark structural discovery as started before the worker begins.

## 7. Proposed route contracts

FastAPI prefix: `/api/v1/catalog`. UI must use the existing same-origin BFF convention, not call FastAPI/Elasticsearch directly.

| Method/path | Request/behavior | Response |
| --- | --- | --- |
| `POST /elastic/connections/validate` | Approved connection reference | Safe validation result; no credential echo |
| `POST /elastic/connections/discover` | Connection reference, datasource context if needed for duplicate indicators | Exact selectable names/types, already-attached state |
| `POST /elastic/targets` | Datasource ID, reference, exact name/type, optional description, refresh preference | Saved target ID and discovery acceptance state; reuse Oracle response convention |
| `GET /elastic/targets?datasource_id=...` | Saved targets for datasource | IDs, names/types, description, statuses/timestamps, readiness and saved field counts |
| `GET /elastic/targets/{id}` | Saved target | Details and curated structural JSON |
| `PATCH /elastic/targets/{id}` | Description only for this slice | Updated saved target |
| `GET /elastic/targets/{id}/fields` | Saved active fields | Typed fields/capabilities, parent relationships, descriptions and curated mapping extras |
| `PATCH /elastic/fields/{id}` | Description only | Updated saved field |
| `PATCH /elastic/targets/{id}/descriptions` | Explicit list of dirty field IDs/descriptions | Atomic update of only those fields; align response with existing Oracle bulk contract |

For bulk editing, keep target Details description saved separately, matching the established Overview-versus-Columns separation. If the live Oracle bulk API accepts a table description too, document that capability but do not make the UI silently save a different tab. Reject duplicate field IDs and fields belonging to another target before writing anything.

Use existing PATCH omitted/null/blank semantics consistently. Identity, capabilities, types, flags and mapping JSON are not client-writable through description routes. Do not add deletion, field-creation, mapping-write, statistics or regeneration routes here.

Requests and errors should follow current API conventions for invalid input, missing entities, duplicate attachment, dependency failure and authorization. Confirm actual status codes in existing Oracle handlers rather than introducing a parallel convention.

## 8. Structural discovery details

### Target inputs

Read target resolution, mappings and field capabilities, plus the relevant alias/data-stream definition when needed. Curate extra mapping configuration; do not store a raw dump of the entire cluster or index settings.

For an alias, preserve relevant filter/routing and membership information per backing resource. Never replace its query identity with an unrestricted backing-index name. For a data stream, preserve the stream name and timestamp field. Do not flatten everything into a plain-index identity.

Metadata requests are separate calls, not a transaction in Elasticsearch. Compare resolved membership before/after collection where needed; if membership changed during the read, retry within the existing bounded policy rather than publish a known inconsistent combination. No distributed-lock framework is required.

### Mapping traversal

Build one saved field per `(target_id, field_path)` from the complete mappings:

- Traverse `properties` recursively for object/nested fields.
- Traverse a field's `fields` collection for multi-fields; set `is_multi_field = true` and its actual parent.
- Read persisted `runtime` definitions, setting `is_runtime`; request-only runtime mappings are not discoverable and are excluded.
- Derive `parent_field_id` from mapping structure, not by splitting every dotted name.
- Set `nested_path` from the nearest applicable nested ancestor; retain deeper ancestry in curated extras if needed.
- Treat `flattened` or unsupported complex types as their declared types; do not invent children from unseen documents.
- Distinguish Elasticsearch field-alias mapping type from target aliases and from the catalogue's existing display `alias` attribute. Store an ES field alias's referenced path in curated mapping extras.
- Include recognized metadata fields consistently using capability metadata indicators; do not treat arbitrary underscore names as proof.
- Do not execute runtime scripts or copy their full source into UI/logs. A safe mapping summary is sufficient.

### Capabilities and multiple mappings

Use field capabilities to determine searchable/aggregatable behavior. Mappings remain authoritative for exact mapping structure; field-capability type families may be broader than concrete mapping types.

For aliases and data streams, inspect all returned backing-index mappings, not just the first:

- Same compatible type/structure: one merged field.
- Incompatible type: `has_type_conflict = true`; nullable `data_type` rather than an arbitrary winning type; record observed types in JSON.
- Missing in some indices: record presence information separately; absence is not automatically a type conflict.
- Differing search/aggregation capabilities: expose conservative booleans and supporting differences; never imply target-wide availability from one index.
- Different runtime/multi-field/nested-parent definitions: do not silently select one. Preserve variants/warnings in JSON and use conservative scalar representation. Document any ambiguous parent/nested relationship explicitly.
- Unsupported/ambiguous normalization is not permission to drop the field. Preserve its name/type information or fail publication with a safe unsupported-structure error if a truthful model representation is impossible.

Representable conflicts are warnings on a successful discovery, not failed jobs. Transport failures, missing required permissions and incomplete collection are failures.

### Publication

Collect/normalize outside the application database write transaction. In one short transaction:

1. Recheck target/run freshness using the existing Oracle pattern.
2. Upsert fields by target/path, preserving IDs and saved descriptions.
3. Resolve parent links after IDs are available; parents must belong to the same target and no cycles may be introduced.
4. Replace only the owned structural portions of JSON, preserving unrelated future statistics/enrichment data.
5. Save successful structure status/time and readiness.

Do not truncate identifiers to fit column lengths. Validate limits and fail with a useful safe error; expand model lengths only through a reviewed migration if required.

For future refresh compatibility, fully verified target membership changes can legitimately remove fields. Soft-deactivate missing fields only after a complete, authorized, stable snapshot; reactivate matching paths with preserved descriptions if they reappear. Never infer deletion from a timeout, permissions loss or partial response. Do not implement public refresh/deletion routes in this slice, and do not change Oracle reconciliation behavior.

## 9. Models and status semantics

### Existing design fields to preserve

`ElasticsearchTarget`: ID, datasource, actual name/type, description, document grain, env reference, JSON, connectivity/metadata/embedding status, refresh preference, metadata refresh/update dates and inherited record timestamps/activity.

`ElasticsearchField`: ID, target, parent, full path, optional display alias/description, datatype, multi-field/runtime/searchable/aggregatable/metadata flags, nested path, type-conflict flag, JSON, metadata status/times and inherited record attributes.

Reuse these if present in the live application. Do not recreate existing ES tables from scratch.

### Minimal proposed target additions

| Field | Meaning |
| --- | --- |
| `schema_status` | Structural discovery: not_started/in_progress/pass/fail |
| `schema_refreshed_at` | Latest accepted structural-discovery trigger |
| `schema_updated_at` | Last successful complete structural publication |
| `connectivity_checked_at` | Last completed source connectivity/access check |

Use the same enum and timestamp conventions as Oracle. UI wording may say **Structure** while the API uses `schema_status`. Reuse actual existing equivalents rather than creating duplicate fields.

No description status, Celery task-ID column, statistics columns, new cluster table or per-backing-index table is required.

| Event | State |
| --- | --- |
| Attachment saved/task queued | Structure not_started; trigger timestamp recorded |
| Worker starts | Structure in_progress |
| Complete publication | Structure pass, schema_updated_at advances |
| Failure/retry exhaustion | Structure fail; prior published structure remains intact |
| Successful discovery with type conflicts | Structure pass; field conflict indicators/warnings |

Connectivity check failure affects connectivity status; mapping permission/normalization failure should not automatically claim the server is unreachable. Classify errors consistently.

Keep metadata/embedding status not_started because statistics/enrichment are deferred. Saving structural JSON or a manual description does not set metadata status to pass. Generic record updated time is not a substitute for structural successful-publication time.

Readiness is based on a previous successful structural publication, not merely the current status. A saved explorer remains available during a later refresh/failure. A truly empty, successfully inspected index may have zero fields and still be ready.

## 10. Celery: one shared chatql queue

Keep engine-specific named tasks:

```text
oracle.discover_structure  -> chatql
elastic.discover_structure -> chatql
future application tasks   -> chatql (unless explicitly changed later)
```

Register the new wrapper in the existing app. Use existing broker/result-backend settings and deployment image. No separate ES worker deployment/repository is needed.

The wrapper takes target ID and existing-style run token. It delegates to the plain service method and applies existing bounded retry policy. Never pass credentials, sessions, live clients or model objects through the broker. Never call `.get()` inside a worker to wait for another task. No chain/chord is needed for this single structural task.

Audit all queue references, not only `task_default_queue`:

- `task_queues`, routing keys/exchanges where explicitly configured, `task_routes`.
- `queue=` on decorators, `.apply_async`, `.send_task` or enqueue helpers.
- Worker `-Q` arguments in README/scripts/Docker entrypoints/Helm values/templates.
- Tests and any scheduling configuration that names the old queue.

Change routing to `chatql` consistently. Preserve Oracle task names and existing result handling. One shared queue means both engines share capacity; do not promise priority isolation or scale worker concurrency as part of this feature.

Deployment transition: changing configuration does not transfer existing messages. Either drain the old queue before the cutover, or temporarily run compatible workers consuming old and new queues while producers switch; then remove the old subscription once drained. Do not purge messages. Ensure workers know the ES task before enabling its producer/UI.

The current review found no worker launch command in the inspected deployment manifests. First locate any separate worker implementation branch/configuration; do not assume a worker template exists. Review applicable environment values and record exact paths in the implementation report. If a worker definition must be added, it uses the API image with a separate worker command targeting `app.workers.celery_app:app` and consuming `chatql`; the API continues to start Uvicorn. No live deployment is authorized by this guide alone.

## 11. UI implementation and Oracle differences

All admin screens remain under `/admin/*`, with the existing Admin shell and a single **Chat App** return action. Only Datasources appears in admin navigation. Future entitlement enforcement belongs in the BFF/UI access helper; preserve current access behavior and existing API-key protection.

### Shared screens

| Screen | Required ES behavior |
| --- | --- |
| Datasource home | Mixed Oracle/ES/Neo4j cards. No datasource progress status. ES counts grouped by nonzero type; empty reads `0 Index`. Last updated visible. Entire card clickable/hoverable. |
| Create datasource | Single page. Enable Oracle and Elasticsearch; Neo4j stays disabled. Name/engine immutable after creation. Optional description. New datasource appears immediately with zero targets. |
| Datasource details | Inline editable description, target cards, Add target. UI-only name search above the list, not nested inside a target. No dedicated edit-datasource page. |
| Add target | Connection -> selection -> review stepper. Exact names/types, disabled duplicates, safe validation/retry states. No secrets in form. |
| Review | Datasource, engine, target name/type, reference name, selected refresh preference and structural background work. No statistics/LLM completion promise. |

The refresh control retains Off/24 hours/7 days/30 days preferences. Do not show connectivity-schedule or initial-discovery explanatory statements beside it. Scheduling itself is deferred: avoid claiming that selecting a preference activates a working scheduler.

### Target cards and explorer

- Card status order: Connectivity, Structure, Metadata; metadata is not started/not collected in this slice, not an endless spinner.
- One-line truncated descriptions with full text on hover/focus. Truncated names also expose full accessible text.
- Use the existing circular status icons and concise timestamp tooltips; no legend or extra timing warning.
- Show saved field counts after successful discovery. Queued uses a clock; active work uses a spinner. Initial incomplete targets cannot open the explorer.
- Poll only queued/running structural work with cleanup/backoff using existing UI conventions. Never poll forever because the unimplemented metadata stage is not_started.
- Preserve selection, focus, filters and drafts during background reads.

The ES explorer has exactly two levels:

```text
Datasource
    Target A
    Target B
```

No cluster, backing-index, schema, field or field-group nodes in the left tree. Multi-fields are shown with their parent information in the Fields tab, not as navigation levels.

Selecting a target opens two tabs:

1. **Details**: actual name, type, description editor, structural timestamps/readiness and curated target facts. Document grain may be displayed if already stored; adding a new editing workflow for it is not required here.
2. **Fields**: searchable field cards with full path/type, capability flags, multi-field/runtime/nested/conflict information, description text area and individual Update action. Mapping extras can expand inline. Do not display raw scripts/JSON blobs as the primary UX.

Save only dirty descriptions. Reverting text clears dirty state. Save all applies to dirty fields in the selected target, including ones hidden by filtering; it does not silently save the Details description. Switching tabs preserves drafts. Navigation uses the existing Save/Discard/Stay guard. Failed saves retain drafts. Use the label **Unsaved changes** for all dirty text.

### Deliberate divergence from Oracle

| Oracle | Elasticsearch |
| --- | --- |
| Database -> schema/user -> table/view explorer | Datasource -> target only |
| Table Overview + Columns | Target Details + Fields |
| Database business label plus source identifier | Actual target name/type initially; no new label field |
| SQL datatype, nullable, PK/FK/index attributes | Mapping datatype, searchable/aggregatable, nested/runtime/multi-field/conflict attributes |
| Relational keys/index/relationship sections | No copied PK/FK/index sections; ES target is itself an index/alias/data stream |
| Database count on datasource card | Nonzero counts by Index/Data stream/Alias |
| Stable database hierarchy | Alias/data-stream membership can evolve; field-type differences are normal to surface |

Do not accidentally copy obsolete UX notes: datasource Pending status, standalone edit screens, raw statistics examples, multi-level ES field trees, API-side Admin gating or claims that Beat/LLM are implemented. Latest requirements and current verified behavior take precedence.

### UI file-level plan

Paths below are relative to `dvh-chatql-ui`. Verify helpers' actual names before adding equivalents.

| File/component | Responsibility |
| --- | --- |
| `src/components/catalogue/AdminWorkspace.tsx` | Route/selection dispatch to Oracle versus ES; preserve shared shell and dirty-navigation checks. |
| `src/components/catalogue/CatalogueHome.tsx` | Mixed-engine counts, ES creation enabled, zero-state and last-updated display. Locate actual creation component if separate. |
| `src/components/catalogue/DatasourceDetail.tsx` | Select engine-specific list/card/onboarding behavior. Keep datasource description and search placement shared. |
| `src/components/catalogue/Onboarding.tsx` | Reuse shell/stepper where straightforward. Keep Oracle input/validation intact; dispatch to ES-specific connection/target selection. |
| `src/components/catalogue/ElasticOnboarding.tsx` — proposed if needed | ES reference validation, candidate/type selection and review payload. Avoid a duplicated entire admin shell. |
| `src/components/catalogue/ElasticExplorer.tsx` — proposed | Two-level navigation and Details/Fields tabs; poll saved readiness and load saved fields. |
| `src/components/catalogue/ElasticFieldEditor.tsx` — proposed | Field-card attributes, description draft state, individual and bulk saves. Reuse proven editor primitives where available. |
| Existing `OracleExplorer.tsx` / `TableEditor.tsx` | Regression reference; do not rewrite solely to make a generic abstraction. |
| Existing catalogue client/types modules | Add discriminated ES DTOs/API methods; never reuse Oracle schemas by coercing ES targets into databases. |
| Existing catalogue BFF catch-all `route.ts` and proxy helper | Allow explicit elastic paths/methods; validate payload/query and preserve identity/auth/same-origin protection. Exact paths require current review. |
| Existing admin layout/access helper | Reuse access boundary, no duplicate auth layer or broadened bypass. |
| Catalogue component/BFF tests | Cover routing, fields/drafts, polling and Oracle regression. |

Use current field-list loading/pagination conventions after inspection. Target-card name search stays local with no new search endpoint or pagination. For a very large field list, reuse existing paging/virtualization rather than add a bespoke framework; bulk-save scope must remain explicit and not lose hidden drafts.

## 12. Migration plan

Prefer one new additive migration for the missing target structural columns, if needed. Start from the actual current SQLModels and migration graph, not a copied design baseline.

1. Inspect existing ES table creation and current heads/parents from source files.
2. If merges/multiple heads are being handled by another developer, do not rewrite or resolve them as part of this work. Obtain the agreed integration baseline.
3. Update SQLModel first, using current schema helpers, enum/check conventions and timezone types.
4. Run Alembic autogeneration in the approved development environment.
5. Review every operation. Expected changes are narrowly limited to missing ES structural status/timestamps; existing ES/Oracle/query/checkpoint tables must not be dropped/recreated.
6. Add safe defaults for a new non-null status; timestamps remain nullable. Do not claim old targets have a successful structural snapshot without evidence.
7. Review existing rows before any constraint/uniqueness change. No uniqueness change is part of the baseline plan.
8. Test upgrade -> downgrade to the immediate predecessor -> upgrade on an isolated Oracle test schema or explicitly approved development target. Preserve unrelated tables/data and record before/after revisions.
9. Check model drift after upgrade. Explain any necessary manual adjustment to the autogenerated revision.

No stamping, migration squashing, deletion of prior versions, downgrade-to-base or unrelated merge revision. SQLite migration checks are supplementary, not Oracle validation. A source review is not permission to apply live migrations.

## 13. Testing checklist

### Connection/onboarding

- Valid, missing, malformed and non-allowlisted references; no value leakage.
- Invalid credentials, TLS failure, timeout, insufficient metadata privileges and empty accessible inventory.
- Exact target types and names; hidden/system/backing resources filtered as intended.
- Target disappears or changes type between selection and create.
- Parent engine validation, duplicate/concurrent create, persistence versus enqueue failure.

### Normalization/publication

- Plain fields, object children, nested fields, multi-fields, persisted runtime and field aliases.
- Dotted field names and unsupported mapping types are not misparsed.
- Alias across indices with compatible/conflicting types, missing fields and differing capabilities.
- Data stream with several backing indices; membership changes during collection.
- Partial failures never publish a falsely complete catalogue.
- Parent IDs same target, stable field IDs, preserved descriptions and unrelated JSON keys.
- Empty index ready state; names too long are not truncated.
- Repeated/stale task delivery, retry exhaustion, rollback and previous-snapshot availability.
- No search/count/aggregation/document or mapping-write APIs called.

### Queue/integration

- Both Oracle and ES tasks register and route to `chatql`.
- Existing Oracle decorator/enqueue overrides no longer route to the old queue.
- Worker command consumes the shared queue; broker/backend unchanged.
- In a controlled worker test, attach a target, observe not_started -> in_progress -> pass/fail, then read saved explorer data.

### API/BFF/UI

- Reads return saved state without calling ES or enqueueing work.
- PATCH accepts only allowed descriptions; bulk update rejects cross-target IDs atomically.
- All admin paths remain under `/admin/*`; Chat App return control and current access behavior preserved.
- ES engine creation, counts, connection stepper, target cards and two-level explorer.
- Runtime/multi-field/conflict UI, truncation/accessible full names, individual/save-all/dirty guard behavior.
- Poll cleanup and no polling loop on deferred metadata status; polling does not overwrite drafts.
- Oracle existing creation/onboarding/explorer/edit flows pass regression tests.

Use the existing venv and repository test scripts. Distinguish mocked/unit tests, broker integration and live ES/Oracle verification in the report. Do not install packages, fetch secrets or connect to unapproved systems merely to satisfy a test checklist.

## 14. Implementation checkpoints

1. **Read-only review:** exact current paths, models, migration graph, queue settings and UI divergence report.
2. **Shared queue:** focused code/config/test changes; documented drain/cutover plan, no deployment yet.
3. **API onboarding/models:** additive model migration where required, reference validation, selection/attachment and saved list/detail APIs.
4. **Structural worker:** normalization/publication and failure tests; no statistics/LLM placeholders.
5. **Explorer/edit APIs and BFF:** saved fields and scoped description saves.
6. **UI:** shared screens plus ES-specific explorer/editor, preserve Oracle behavior.
7. **Validation/handoff:** actual test results, migration round-trip evidence, remaining gaps and exact file list.

Keep each Copilot instruction focused on the current checkpoint. Do not implement future stages or introduce abstractions simply because other engines may need them later.

## 15. Compact prompts for the current-code review

### API/models/migrations

> Read-only, no subagents: inspect develop catalogue routes/services, ES target/field models, migration graph, ES client/config and Celery queue/routing/worker startup files. Report exact paths, symbols, ES creation revision/current heads, missing structural status fields and changes needed for one shared chatql queue. Do not read secret values, edit files, check out branches, run tests or connect to databases. Return findings even if a tool fails.

### UI/BFF

> Read-only, no subagents: inspect the UI develop catalogue shell, datasource creation/details, Oracle onboarding/explorer/editors, shared client/types and BFF routes/access helper. Give exact file paths and existing behavior. Identify the smallest changes for Elasticsearch targets with two-level Datasource -> Target navigation and Details/Fields tabs. Highlight differences from Oracle and outdated UX guidance. No edits, checkout, installs or tests.

## 16. References

- [Elasticsearch resolve-index API](https://www.elastic.co/docs/api/doc/elasticsearch/v8/operation/operation-indices-resolve-index)
- [Elasticsearch mapping API](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-get-mapping)
- [Elasticsearch field capabilities API](https://www.elastic.co/docs/api/doc/elasticsearch/v8/operation/operation-field-caps)
- [Elasticsearch alias API](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-get-alias)
- [Celery task routing](https://docs.celeryq.dev/en/stable/userguide/routing.html)

Check these APIs against the actual supported server/client versions. This guide is an implementation contract, not a claim that the described feature or migration has already been deployed.

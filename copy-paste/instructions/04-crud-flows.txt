# Datasource and Oracle contracts

## Final UX

Home: clickable datasource cards, description, engine, updated date; no Open button,
progress status, audit history or extra admin navigation. High-level counts only:
Oracle databases; Neo4j graph databases; ES separate Index/datastream/alias counts,
omit zero categories, use 0 Index if empty. Creation is one page: engine/name/description,
only Oracle enabled. Immediately show empty datasource with 0 databases. Name/engine
immutable; description inline. No dedicated edit screen.

Add database: Connection > Select database > Review. Validate authorized environment
reference, discover exact accessible names, select one (already attached disabled),
review datasource/engine/database/reference/work, choose refresh, Create and start.
Changing reference invalidates validation. No version/examples/chat-availability text.
No connectivity-schedule or initial-discovery statements beside refresh selector.
Refresh options: Off=null, 24h=24, 7d=168, 30d=720. Explicit selection required; artwork's
24h is not an agreed default. Controls schema/metadata only; connectivity remains daily.

Datasource detail: two-column database cards; client-only name search over complete
list, no backend name search or pagination, no count beside search. Description is
one truncated line with full hover/focus/tap text. Connectivity > Schema > Metadata:
green tick, blue spinner, red cross, gray clock with labels; no legend. Structural
counts when available, loader/queued message otherwise. Footer: Schema updated and
Metadata updated. Concise tooltips: Connectivity + Checked; Schema/Metadata + Refresh
triggered + Results updated. Initial incomplete structure disables navigation. Prior
complete catalogue remains available on later refresh/failure. Poll only active work.

Explorer: Datasource > Database > Schema/User > Table/View. Plus/minus expands, name
selects; no column nodes. Database/schema description, counts, Generate with AI and
Save/Discard. Table Overview/Columns tabs: description editable, metadata/facts read-only.
No alias/grain editing now. Columns are cards, not a wide description grid. Include
individual Save and table-scoped Save all. Metadata displayed as values, not raw JSON.

## Endpoints

Relative to /api/v1/catalog. Preserve current chat/runtime URLs.

| Method | Path | Responsibility |
|---|---|---|
| GET | /datasource | Mixed-engine cards/counts, no processing status |
| POST | /datasource | Create; 201 |
| GET | /datasource/{id} | Header/description/counts |
| PATCH | /datasource/{id} | Description only |
| POST | /oracle/connections/validate | Bounded authorized reference validation |
| POST | /oracle/connections/discover | Exact accessible choices, selection identity |
| POST | /oracle/databases | Attachment + durable job intent; 202 |
| GET | /oracle/databases?datasource_id={id} | Complete cards + active-work indication |
| GET | /oracle/databases/{id} | Overview/status/dates |
| PATCH | /oracle/databases/{id} | Description and/or refresh interval |
| GET | /oracle/databases/{id}/schemas | Tree children |
| GET | /oracle/schemas/{id} | Schema detail |
| PATCH | /oracle/schemas/{id} | Description |
| GET | /oracle/schemas/{id}/tables | Table/view children |
| GET | /oracle/tables/{id} | Overview, compact indexes/relationships |
| PATCH | /oracle/tables/{id} | Description only |
| GET | /oracle/tables/{id}/columns | Cards with compact metadata |
| GET | /oracle/columns/{id} | Expanded column metadata |
| PATCH | /oracle/columns/{id} | Individual description save |
| PATCH | /oracle/tables/{id}/column-descriptions | Atomic changed-column save |
| POST | /oracle/tables/{id}/description-generations | table / columns / table_and_columns; 202 |
| POST | /oracle/schemas/{id}/description-generations | Schema description only; 202 |
| POST | /oracle/databases/{id}/description-generations | Database description only; 202 |
| GET | /oracle/description-generations/{job_id} | Authorized compact status |
| GET | /oracle/description-generations/{job_id}/result | Complete ready proposal |
| GET | /oracle/description-generations?entity_type=table&entity_id={id} | Requester's outstanding job on return |
| POST | /oracle/description-generations/{job_id}/dismiss | Discard completed proposal |

No separate database /status initially. No public CRUD creation of discovered entities,
arbitrary metadata/status/type writes, delete/deactivate or source writes. Future manual
/refresh or failed-ingestion /retry reuse pipeline, but defer routes until UX added.

## API contracts

Reuse auth/entitlement dependencies; no invented trusted headers. Resolve ancestry
on child access. Job IDs are not authorization. Pydantic contracts in schemas/catalog;
SQLModel table classes stay in db/models.py. PATCH rejects unknown/immutable fields,
omitted unchanged, null clears nullable only. Bound text/payloads and source I/O.
Return JSON objects, timezone-explicit dates, null for absent stats, no CLOB strings.
Avoid N+1 and unbounded ORM relationship serialization.

Bulk save: items=[{column_id,description}], optional generation_job_id. Validate every
column belongs to selected table; write only changed columns atomically; reject all
on one invalid item. Return saved values/updated_at. Table description saves separately.
Saving descriptions changes ordinary updated_at, never collection results timestamps.

Attach: datasource_id, connection_ref, selected_database_key, auto_refresh_interval_hours.
Only authorized/allowlisted references. Never return values/passwords/full DSNs or driver
exceptions. One reference may expose one PDB only; don't promise server enumeration.
Revalidate selection identity, permission and duplicates at submit. Persist attachment
and pending job together, publish after commit, recover missed publication.
201 create, 202 accepted, 200 read/save; reuse repo 403/404 policy, 422 validation,
409 duplicate/active-work conflict/not-ready. Unknown jobs are not queued forever.

## Editing and generation

One editing session per selected table spans Overview/Columns. Save enables only if
text differs from saved value. Save all counts dirty columns, including filtered ones.
Individual Save clears that column; reverting text clears dirty state. Label all edits
Unsaved changes, regardless of manual/generated origin. Preserve drafts when switching
tabs. Leaving any entity with dirty content: Stay / Discard and leave. No multi-table
draft cache. Failed saves keep text. Browser refresh can warn but durable manual-draft
recovery is not promised in this version.

Generate dialog: explicit scope, optional multiline context, Cancel/Generate. Schema/
database scope does not regenerate descendants. Confirm replacing existing unsaved
drafts before generation. Initial-enrichment concurrent editing is out of scope.
Keep current descriptions while running; disable affected edit/save/generate actions.
POST/202 then poll ~3-5 seconds with backoff. Fetch complete results once, compare with
saved values, populate editors without catalogue writes. No partial-token edits.
Running jobs may outlive navigation; recover per user/entity on return. Never populate
another selected entity. Mark saved/discarded proposal items handled so they don't return.
Generation failure keeps existing descriptions/context. UI may window long column lists.
Current handoff prioritizes API; mockups are reference, not implemented frontend.

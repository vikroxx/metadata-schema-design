# Query Library — UI and BFF implementation specification

Date: 22 October 2026

## Scope

Add a personal Query Library screen for the signed-in user. It lists positively rated query responses with their extracted standalone question. Users may edit question text or hide an entry. No automatic reuse, execution, insertion into chat, new admin entitlement, or changes to chat streaming.

Backend field names are exactly `user_text` and `query`. Oracle SQL, Elasticsearch JSON DSL and Neo4j Cypher all use the same screen. The query already exists when the row is created; only user_text is generated asynchronously.

Read `API.md` alongside this document. This specification does not claim these UI paths already exist; verify current release routing, layout, BFF helpers and design conventions before editing.

## Entry point and layout

- Add a single **Query Library** navigation entry in the existing signed-in chat application, not under Admin.
- Proposed page: `/query-library`; use the existing authenticated layout and a straightforward way back to Chat.
- Use available content width and existing typography/components. Avoid a narrow centered panel with large empty margins.
- One paginated table/list, not a detail-page hierarchy.

| Column | Presentation |
| --- | --- |
| Question | `user_text`; wrap reasonably; Edit action when allowed |
| Datasource | Human-readable `datasource_label`, with existing engine badge if available |
| Query | Read-only code excerpt, expandable to full content; language highlighting when supported |
| Actions | Edit question and Delete |

Show created/updated timestamps as compact secondary information or in the expanded row, following existing timezone formatting. Keep internal conversation/thread IDs out of the main visual table. Preserve the exact query content; no LLM calls or query parsing heuristics in the browser. ES JSON may be pretty-printed for display, without modifying the stored value.

Pagination is server-backed, **10 entries per page**, with total count and previous/next or the existing pagination component. No infinite scroll or client-side download of the entire library. Do not add search/filter features in this slice.

## Row states

| Backend status | Question area | Edit | Delete |
| --- | --- | --- | --- |
| `in_progress` | Spinner and “Preparing question…” | Disabled | Enabled |
| `pass` | Saved `user_text` | Enabled | Enabled |
| `fail` | “Couldn’t prepare question. Add it manually.” | Enabled | Enabled |

The datasource and definitive query remain visible in every state. Do not hide the whole row while its question is being generated.

Inactive rows are excluded by the API and must not appear. Poll the current page at a modest interval (proposed five seconds) only while it contains in-progress rows and the page is visible. Stop on navigation/unmount, when there is no in-progress row, or on a terminal authorization error. Ordinary refetch on return/focus is sufficient. No SSE, websocket, global background polling, or task-status endpoint.

API restarts may leave an entry in progress; this release accepts that limitation. Do not infer failure from elapsed time or expose a non-existent retry API.

## Edit interaction

1. Edit opens an inline multiline text area for that row, prefilled with user_text (empty on failure if absent).
2. Show Save and Cancel. Save is enabled only for changed, nonblank text within the API limit (proposed 4,000 characters).
3. PATCH sends only `{ "user_text": "..." }`.
4. On success, display server-returned text/status/timestamp. A manual save after fail results in pass.
5. On error, preserve the draft and show a concise inline error. A 409 indicates that editing is not currently allowed; refetch safely without silently discarding the draft.

Allow one row editor at a time for simplicity. On page/navigation/other-row changes with unsaved text, ask to discard or stay using existing UI conventions. Polling/refetch must not replace a dirty draft. No Save All, AI regenerate, query editing, or separate edit page.

## Delete and feedback behaviour

Use a simple confirmation: **“Remove this entry from your query library? Your feedback will remain unchanged.”**

- DELETE hides the entry after server success; use the existing pending/error pattern.
- Do not call the feedback-delete endpoint and do not change the chat thumbs-up icon.
- After deletion, refetch count/page. If the page is empty and not the first page, move back one page and refetch.
- Delete remains enabled during extraction. Late task completion must not restore the row.

Existing chat feedback semantics:

- A new thumbs-up creates/reactivates an entry without waiting for the LLM.
- Unlike hides that entry through the existing feedback API; UI must not issue a second library-delete request.
- Unlike followed by like restores the same entry.
- A duplicate positive request does not restore an entry deleted from the library.
- No new streaming events or response fields are needed just to create library entries.

## BFF/API contract

| Browser-facing route | Upstream operation |
| --- | --- |
| `GET /api/query-library?page=1&page_size=10` | `GET /api/v1/query-library` |
| `PATCH /api/query-library/{id}` | `PATCH /api/v1/query-library/{id}` |
| `DELETE /api/query-library/{id}` | `DELETE /api/v1/query-library/{id}` |

Reuse existing server session and upstream header helpers. The BFF derives user identity from the session and supplies the existing trusted identity header; never trust browser-provided user IDs. Keep the API key server-side. Preserve upstream status codes and normal error handling without exposing raw internal exceptions.

List response:

```text
{ items: [...], page: 1, page_size: 10, total: 23 }
```

Each item contains `id`, `conversation_id`, `user_text` (nullable), `query`, `status`, `created_at`, `updated_at`, and joined `thread_id`, `datasource_id`, `datasource_label`, `engine_type`. PATCH returns the saved item; DELETE returns 204.

Empty state: **“No saved queries yet. Like a query response to add it here.”** Use ordinary loading/error/retry states for the list request. A missing query in a liked non-query response does not produce a library entry; do not promise that every chat thumbs-up produces one.

## Minimal file changes

Paths are relative to `dvh-chatql-ui`; use existing equivalents after checking the branch.

| File | Change |
| --- | --- |
| `src/app/query-library/page.tsx` (new, or existing route-group equivalent) | Authenticated page using existing layout |
| `src/components/QueryLibrary.tsx` (new) | Table, pagination, inline editing, delete and conditional polling |
| `src/lib/queryLibraryApi.ts` (new) | Minimal typed GET/PATCH/DELETE calls and DTOs, or reuse the established client module |
| `src/app/api/query-library/route.ts` (new) | GET BFF proxy |
| `src/app/api/query-library/[id]/route.ts` (new) | PATCH/DELETE BFF proxy |
| Existing chat navigation/header component | One link to Query Library; locate actual component before editing |
| Focused tests under existing UI test layout | Screen and BFF coverage |

Reuse existing `getSessionUser`/upstream helpers; modify them only if strictly necessary. Do not rewrite `chatStream.ts`, chat-turn proxy, authentication, or the feedback UI. Existing feedback requests already trigger backend library changes. No new packages should be needed.

## Acceptance checks

- Owner sees only their entries, 10 per page, correct total and datasource labels.
- SQL, JSON DSL and Cypher display correctly, including multiline/long content, without executing or altering it.
- In-progress row displays its query and spinner; Edit disabled, Delete enabled.
- Pass/fail permit editing; unchanged/blank/over-limit Save disabled; failed extraction can be manually completed.
- Draft survives polling and failed save. Navigation guard prevents accidental loss.
- Delete leaves feedback positive, removes the row and adjusts pagination correctly.
- Unlike hides; a genuine re-like restores; repeated positive requests do not restore a library-deleted entry.
- Polling is scoped to the visible current page and cleaned up properly.
- BFF uses trusted session identity and does not expose API credentials; unauthorized/error cases are handled.
- Existing chat feedback/streaming and navigation continue to work.
- Run the repository's existing lint/test/build commands, preserving its custom build script. Report what actually passed and any blockers.

# Datasource and Oracle UX reference

Approved flow reference, 11 October 2026. These are illustrative designs, not
screenshots of implemented application behavior. Read the text contracts alongside
the editable Excalidraw files; example statistics do not define collection policy.

## Datasource management and database onboarding

- [Core flow overview](../ux/datasource/core-flow-overview.png)
- [All 16 screens](../ux/datasource/all-screens-overview.png)
- [Editable board](../ux/datasource/final-datasource-onboarding.excalidraw)
- [Behavior contract](../ux/datasource/UX-CONTRACT.txt)

Includes mixed-engine home, Oracle-only creation, inline datasource description,
connection-reference validation, database selection/review, refresh choices,
queued/database status cards, hover states and client-side database-name search.

## Oracle explorer and description editing

- [Key screens](../ux/oracle-explorer/key-screens.png)
- [All 16 screens](../ux/oracle-explorer/overview.png)
- [Editable board](../ux/oracle-explorer/oracle-explorer.excalidraw)
- [Behavior contract](../ux/oracle-explorer/UX-NOTES.txt)

Includes database/schema/table/view selection, column editors, individual/bulk
saves, contextual generation, running/failure states and unsaved-navigation guard.
Each folder also includes separately editable and full-resolution numbered screens.

Use the simplest supported behavior: background jobs plus polling, one selected
entity editing session, and explicit Save. Do not implement a multi-table draft
manager or an SSE generation stream. Datatype statistics remain deferred.

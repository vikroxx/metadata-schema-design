# Copy-and-paste catalogue handoff

No ZIP, Excalidraw application, package installation or build is required.

## Instructions

Open each numbered file under [instructions](instructions), choose Raw if needed,
copy all its text, and save it under the same numbered filename in one local folder.
Do not remove the YAML header from 02-SKILL.txt. Copy files 01–08 first; 09–11 add
the detailed UX references. Copilot can arrange the files later using the map below.
These copies are identical to the canonical guidance content, without added wrappers.

| Copyable file | Intended path relative to API repo (or staging package) |
|---|---|
| [01-COPILOT-HANDOFF.txt](instructions/01-COPILOT-HANDOFF.txt) | `COPILOT-HANDOFF.md` |
| [02-SKILL.txt](instructions/02-SKILL.txt) | `.github/skills/chatql-catalog-development/SKILL.md` |
| [03-layout.txt](instructions/03-layout.txt) | `.github/skills/chatql-catalog-development/references/layout.md` |
| [04-crud-flows.txt](instructions/04-crud-flows.txt) | `.github/skills/chatql-catalog-development/references/crud-flows.md` |
| [05-celery-flows.txt](instructions/05-celery-flows.txt) | `.github/skills/chatql-catalog-development/references/celery-flows.md` |
| [06-models-and-jobs.txt](instructions/06-models-and-jobs.txt) | `.github/skills/chatql-catalog-development/references/models-and-jobs.md` |
| [07-decisions-and-verification.txt](instructions/07-decisions-and-verification.txt) | `.github/skills/chatql-catalog-development/references/decisions-and-verification.md` |
| [08-catalog-architecture.txt](instructions/08-catalog-architecture.txt) | `docs/catalog-architecture.md` |
| [09-ux-index.txt](instructions/09-ux-index.txt) | `docs/ux-index.md` |
| [10-datasource-ux-contract.txt](instructions/10-datasource-ux-contract.txt) | `ux/datasource/UX-CONTRACT.txt` |
| [11-oracle-explorer-ux-contract.txt](instructions/11-oracle-explorer-ux-contract.txt) | `ux/oracle-explorer/UX-NOTES.txt` |

01 is a temporary handoff, not permanent repo documentation. UX assets may remain
in a local reference folder; they need not be committed to the API repository.
Review existing instructions before integrating anything; preserve unrelated work.

## Browser-only UX previews

For a single-file transfer, use [catalogue-ux.html](browser-previews/catalogue-ux.html).
It includes all 32 datasource and Oracle explorer screens with sidebar navigation.
Copy the complete source into a UTF-8 file named catalogue-ux.html (not .html.txt).
Regenerate it after the individual previews with node scripts/build-combined-ux.mjs.

Each HTML file contains the complete drawing as inline SVG plus a small style block.
Copy its source text, save with the .html extension (not .html.txt), and open locally
in an approved browser. No images, scripts, fonts, network requests, server, Node,
Excalidraw or dependencies are needed on the workstation. Print to PDF is also possible.

These reproduce the existing layouts from the same drawing geometry; they are static
references, not working forms or application components. Example statistics remain
illustrative and do not approve a datatype collection policy. Copilot can implement
the screens in the application's existing React/MUI components from these references.

### datasource

- [01 / Datasource home](browser-previews/datasource/01-datasource-home.html)
- [02 / Create datasource](browser-previews/datasource/02-create-datasource.html)
- [03 / Datasource created](browser-previews/datasource/03-created-empty.html)
- [04 / Datasource detail](browser-previews/datasource/04-datasource-detail.html)
- [05 / Add database · connection](browser-previews/datasource/05-add-connection.html)
- [06 / Connection validated](browser-previews/datasource/06-connection-validated.html)
- [07 / Select database](browser-previews/datasource/07-select-database.html)
- [08 / Review and start](browser-previews/datasource/08-review-start.html)
- [09 / Auto-refresh choices](browser-previews/datasource/09-refresh-options.html)
- [10 / Database added · queued](browser-previews/datasource/10-database-queued.html)
- [11 / Description hover](browser-previews/datasource/11-description-hover.html)
- [12 / Connectivity hover](browser-previews/datasource/12-connectivity-hover.html)
- [13 / Schema hover](browser-previews/datasource/13-schema-hover.html)
- [14 / Metadata hover](browser-previews/datasource/14-metadata-hover.html)
- [15 / Database name search](browser-previews/datasource/15-database-search.html)
- [16 / No matching databases](browser-previews/datasource/16-search-no-matches.html)

### oracle-explorer

- [01 / Database overview](browser-previews/oracle-explorer/01-database-overview.html)
- [02 / Schema description · edited](browser-previews/oracle-explorer/02-schema-edit.html)
- [03 / Table overview](browser-previews/oracle-explorer/03-table-overview.html)
- [04 / View overview](browser-previews/oracle-explorer/04-view-overview.html)
- [05 / Columns · saved](browser-previews/oracle-explorer/05-columns-saved.html)
- [06 / Columns · two edits](browser-previews/oracle-explorer/06-columns-edited.html)
- [07 / One column saved](browser-previews/oracle-explorer/07-individual-save.html)
- [08 / Generate table and columns](browser-previews/oracle-explorer/08-generate-table-columns.html)
- [09 / Generate schema description](browser-previews/oracle-explorer/09-generate-schema.html)
- [10 / Generating descriptions](browser-previews/oracle-explorer/10-generation-running.html)
- [11 / Generated column drafts](browser-previews/oracle-explorer/11-generated-column-drafts.html)
- [12 / Generated table draft](browser-previews/oracle-explorer/12-generated-table-draft.html)
- [13 / All column changes saved](browser-previews/oracle-explorer/13-all-columns-saved.html)
- [14 / Generation failed](browser-previews/oracle-explorer/14-generation-failed.html)
- [15 / Catalogue enrichment · browsing](browser-previews/oracle-explorer/15-enrichment-browsing.html)
- [16 / Leave table with unsaved changes](browser-previews/oracle-explorer/16-unsaved-navigation.html)

Original PNGs and editable diagrams remain separately available under api-guidance/ux.
The preview-generation script is scripts/build-copy-pack.mjs; only the authoring
machine needs Node to regenerate them. Do not execute the generator on the workstation
merely to view a screen.

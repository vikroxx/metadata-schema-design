// Build copyable guidance and dependency-free browser previews from approved UX.
// Run with Node.js from any directory. No packages or network access required.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const guide = path.join(root, 'api-guidance');
const out = path.join(root, 'copy-paste');
const esc = value => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;')
  .replaceAll('>', '&gt;').replaceAll('"', '&quot;');
const write = (name, value) => {
  const dest = path.join(out, name);
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  fs.writeFileSync(dest, value);
};
const files = [
  ['01-COPILOT-HANDOFF.txt', 'COPILOT-HANDOFF.md'],
  ['02-SKILL.txt', '.github/skills/chatql-catalog-development/SKILL.md'],
  ['03-layout.txt', '.github/skills/chatql-catalog-development/references/layout.md'],
  ['04-crud-flows.txt', '.github/skills/chatql-catalog-development/references/crud-flows.md'],
  ['05-celery-flows.txt', '.github/skills/chatql-catalog-development/references/celery-flows.md'],
  ['06-models-and-jobs.txt', '.github/skills/chatql-catalog-development/references/models-and-jobs.md'],
  ['07-decisions-and-verification.txt', '.github/skills/chatql-catalog-development/references/decisions-and-verification.md'],
  ['08-catalog-architecture.txt', 'docs/catalog-architecture.md'],
  ['09-ux-index.txt', 'docs/ux-index.md'],
  ['10-datasource-ux-contract.txt', 'ux/datasource/UX-CONTRACT.txt'],
  ['11-oracle-explorer-ux-contract.txt', 'ux/oracle-explorer/UX-NOTES.txt'],
];
for (const [dest, src] of files) write(`instructions/${dest}`, fs.readFileSync(path.join(guide, src)));

function render(elements, width, height, title) {
  const shapes = elements.filter(e => !e.isDeleted).map(e => {
    if (e.angle) throw new Error(`Rotation not supported: ${e.id}`);
    const common = `stroke="${esc(e.strokeColor)}" stroke-width="${e.strokeWidth}" fill="${e.backgroundColor === 'transparent' ? 'none' : esc(e.backgroundColor)}"`;
    if (e.type === 'rectangle') return `<rect x="${e.x}" y="${e.y}" width="${e.width}" height="${e.height}" rx="9" ${common}/>`;
    if (e.type === 'ellipse') return `<ellipse cx="${e.x + e.width / 2}" cy="${e.y + e.height / 2}" rx="${e.width / 2}" ry="${e.height / 2}" ${common}/>`;
    if (e.type === 'line') return `<polyline points="${e.points.map(p => `${p[0] + e.x},${p[1] + e.y}`).join(' ')}" fill="none" stroke="${esc(e.strokeColor)}" stroke-width="${e.strokeWidth}" stroke-linecap="round" stroke-linejoin="round"/>`;
    if (e.type === 'text') return `<text x="${e.x}" y="${e.y + e.fontSize * .98}" font-family="Arial, Helvetica, sans-serif" font-size="${e.fontSize}" fill="${esc(e.strokeColor)}">${esc(e.text)}</text>`;
    throw new Error(`Unsupported element: ${e.type}`);
  }).join('\n');
  return `<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(title)}" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}"><title>${esc(title)}</title><rect width="100%" height="100%" fill="white"/>\n${shapes}\n</svg>`;
}

const groups = [];
for (const engine of ['datasource', 'oracle-explorer']) {
  const dir = path.join(guide, 'ux', engine);
  const manifest = JSON.parse(fs.readFileSync(path.join(dir, 'manifest.json'), 'utf8'));
  const screens = [];
  for (const item of manifest) {
    const slug = item.screen;
    const doc = JSON.parse(fs.readFileSync(path.join(dir, `${slug}.excalidraw`), 'utf8'));
    const title = doc.elements.find(e => e.type === 'text')?.text ?? slug;
    // Existing PNG previews use 2x the source design dimensions.
    const svg = render(doc.elements, item.width / 2, item.height / 2, title);
    const html = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>${esc(title)}</title>
<style>body{margin:0;background:#f5f6f8;font-family:Arial,sans-serif}header{padding:12px 20px;color:#596273;font-size:13px;border-bottom:1px solid #ddd}main{max-width:1600px;margin:auto;background:white}svg{display:block;width:100%;height:auto}@media print{header{display:none}body{background:white}}</style></head>
<body><header>Static design reference · illustrative data · controls do not perform actions</header><main>${svg}</main></body></html>
`;
    write(`browser-previews/${engine}/${slug}.html`, html);
    screens.push([slug, title]);
  }
  groups.push([engine, screens]);
}

write('README.md', `# Copy-and-paste catalogue handoff

No ZIP, Excalidraw application, package installation or build is required.

## Instructions

Open each numbered file under [instructions](instructions), choose Raw if needed,
copy all its text, and save it under the same numbered filename in one local folder.
Do not remove the YAML header from 02-SKILL.txt. Copy files 01–08 first; 09–11 add
the detailed UX references. Copilot can arrange the files later using the map below.
These copies are identical to the canonical guidance content, without added wrappers.

| Copyable file | Intended path relative to API repo (or staging package) |
|---|---|
${files.map(([dest, src]) => `| [${dest}](instructions/${dest}) | \`${src}\` |`).join('\n')}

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

${groups.map(([engine, screens]) => `### ${engine}\n\n${screens.map(([slug, title]) => `- [${title}](browser-previews/${engine}/${slug}.html)`).join('\n')}`).join('\n\n')}

Original PNGs and editable diagrams remain separately available under api-guidance/ux.
The preview-generation script is scripts/build-copy-pack.mjs; only the authoring
machine needs Node to regenerate them. Do not execute the generator on the workstation
merely to view a screen.
`);
console.log(`Created ${files.length} instruction files and ${groups.reduce((n, [, s]) => n + s.length, 0)} self-contained HTML previews.`);

// Combine existing approved previews; run only on the authoring machine.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const base = path.join(root, 'copy-paste/browser-previews');
const groups = [['datasource', 'Datasource & onboarding'], ['oracle-explorer', 'Oracle explorer']];
const escape = text => text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('"', '&quot;');
const screens = groups.flatMap(([folder, group]) => fs.readdirSync(path.join(base, folder))
  .filter(file => file.endsWith('.html')).sort().map(file => {
    const source = fs.readFileSync(path.join(base, folder, file), 'utf8');
    const svg = source.match(/<svg\b[\s\S]*?<\/svg>/)?.[0];
    const title = source.match(/<title>(.*?)<\/title>/)?.[1];
    if (!svg || !title || /<script\b|\bhref\s*=/i.test(svg)) throw new Error(`Unexpected preview: ${file}`);
    return { folder, group, id: `${folder}-${file.slice(0, -5)}`, title, svg };
  }));
if (screens.length !== 32) throw new Error(`Expected 32 screens, got ${screens.length}`);
const html = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<title>Catalogue UX — Datasource and Oracle</title>
<style>
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#f5f6f8;color:#28303b;font:14px Arial,sans-serif}
nav{position:fixed;inset:0 auto 0 0;width:270px;overflow:auto;background:white;border-right:1px solid #dde0e6;padding:20px 14px}
nav h1{font-size:20px;margin:0 0 8px}nav p{font-size:12px;color:#687180;line-height:1.5}nav h2{font-size:13px;color:#7950ca;margin:22px 8px 8px}
nav a{display:block;color:#374151;text-decoration:none;padding:8px;border-radius:6px;line-height:1.35}nav a:hover,nav a:focus-visible{background:#f0e9fc;color:#6841b0}
main{margin-left:270px;padding:24px}header{max-width:1600px;margin:0 auto 24px}header h2{margin-top:0}header p{color:#687180;line-height:1.6}
section{max-width:1600px;margin:0 auto 36px;scroll-margin-top:16px;border:1px solid #dde0e6;border-radius:10px;overflow:hidden;background:white}
section:target{outline:3px solid #b19eea}section h2{font-size:16px;margin:0;padding:14px 18px;background:#f0e9fc}svg{display:block;width:100%;height:auto}
.skip{position:absolute;left:-9999px}.skip:focus{left:280px;top:5px;background:white;padding:10px;z-index:2}
@media(max-width:800px){nav{position:relative;width:auto;max-height:300px;border-bottom:1px solid #dde0e6}main{margin:0;padding:12px}.skip:focus{left:5px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{nav,.skip,header{display:none}main{margin:0;padding:0}section{break-after:page;border:0;margin:0;outline:0!important}section h2{display:none}}
</style></head><body>
<a class="skip" href="#screens">Skip to screens</a>
<nav aria-label="UX screen navigation"><h1>Catalogue UX</h1><p>32 screens · offline reference<br>Datasource management + Oracle explorer</p>
${groups.map(([folder, group]) => `<h2>${escape(group)}</h2>${screens.filter(s => s.folder === folder).map(s => `<a href="#${s.id}">${s.title}</a>`).join('\n')}`).join('\n')}
</nav><main id="screens"><header><h2>Datasource & Oracle UX</h2><p>Select a screen in the sidebar, or scroll through the complete flow. All visuals are embedded in this file; no network access or installation is needed.<br>Static design references: controls inside the drawings are illustrative, not working application controls. Example statistics are not a finalized collection policy.</p></header>
${screens.map(s => `<section id="${s.id}" aria-label="${escape(s.group)}: ${s.title}"><h2>${escape(s.group)} · ${s.title}</h2>\n${s.svg}\n</section>`).join('\n')}
</main></body></html>
`;
fs.writeFileSync(path.join(base, 'catalogue-ux.html'), html);
console.log(`Combined ${screens.length} screens; ${Buffer.byteLength(html)} bytes. No JavaScript or external assets.`);

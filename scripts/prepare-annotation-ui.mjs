import { readFile, writeFile } from 'node:fs/promises';
import { bindPositionedSelection } from '../dist/positional-selection.js';
import { buildTapReviewHtml } from './annotation-tap/build.mjs';
const [input, output, ...extra] = process.argv.slice(2);
if (!input || !output || extra.length) throw Error('Usage: npm run prepare:annotation-ui -- INPUTS.json OUTPUT.html');
const text = await readFile(input, 'utf8'), packet = JSON.parse(text);
if (!Array.isArray(packet.cases) || !packet.cases.length) throw Error('Missing cases');
const seen = new Set();
for (const c of packet.cases) {
 bindPositionedSelection({ caseId:c.caseId, source:c.source, target:c.target, candidates:[] });
 if(seen.has(c.caseId)) throw Error('Duplicate caseId'); seen.add(c.caseId);
}
await writeFile(output, await buildTapReviewHtml(text), { flag: 'wx' });
console.log(`Created tap annotation form: ${output} (${packet.cases.length} cases; no model calls)`);

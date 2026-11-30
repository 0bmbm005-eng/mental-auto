import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { buildOllamaDailyExtractionRequest, buildAdviceDailyEvidence } from '../../../dist/index.js';
const root = new URL('./', import.meta.url);
const read = async name => JSON.parse(await readFile(new URL(name, root), 'utf8'));
const save = async (name, value) => writeFile(new URL(name, root), JSON.stringify(value, null, 2) + '\n');
// Connectivity is checked before creating the once-only run directory.
await (await fetch('http://127.0.0.1:11434/api/version')).json();
await mkdir(new URL('daily-recheck/', root));
const current = await read('daily-expected.PRIVATE.json');
const previous = [];
for (const name of ['scope', 'decision-order']) {
  const fixture = await read(`../../../test/fixtures/daily-extraction-${name}-expectations.json`);
  previous.push(...fixture.cases.map(row => ({ ...row, id: name + '-' + row.id })));
}
const extra = [
  ['negated-belief', '係員が扉を閉めたとは思わない。', 'inference'],
  ['negated-judgment', '彼が書類を捨てたとは考えない。', 'inference'],
  ['not-executed', '私は書類を捨てなかった。', 'observation'],
  ['thought-action', '作業の順番を考えた。', 'action'],
  ['object-tai', 'たい焼きを買った。', 'action'],
  ['object-plan', '予定表を片付けた。', 'action'],
  ['planning-action', '旅行の予定を立てた。', 'action'],
].map(([id, content, kind]) => ({ id, content, expected: [{ quote: content, kind }] }));
const cases = [...current.map(row => ({ ...row, id: 'repeat0-' + row.id })), ...current.map(row => ({ ...row, id: 'repeat1-' + row.id })), ...previous, ...extra];
const requests = cases.map(row => ({ id: row.id, request: buildOllamaDailyExtractionRequest({ date: '2026-11-29', content: row.content }, 'qwen3.5:9b') }));
await save('daily-recheck/cases.json', cases); await save('daily-recheck/requests.json', requests);
const hashes = {};
for (const name of ['daily-recheck/cases.json', 'daily-recheck/requests.json', 'recheck-daily.mjs', '../../../src/index.ts', '../../../src/grounded-advice.ts']) hashes[name] = createHash('sha256').update(await readFile(new URL(name, root))).digest('hex');
await save('daily-recheck/freeze.json', { frozenUTC: new Date().toISOString(), hashes, note: 'Author expectations and development regressions, not independent labels. Fixed before recheck responses.' });
const results = [];
for (let i = 0; i < requests.length; i++) {
  const { id, request } = requests[i], started = performance.now();
  try {
    const response = await fetch('http://127.0.0.1:11434/api/chat', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(request), signal: AbortSignal.timeout(120000) });
    const raw = await response.text(); await writeFile(new URL(`daily-recheck/${id}.response.json`, root), raw);
    const body = JSON.parse(raw); if (!response.ok || !body.done || body.done_reason !== 'stop') throw new Error('Incomplete response');
    const actual = JSON.parse(body.message.content);
    buildAdviceDailyEvidence({ date: '2026-11-29', content: cases[i].content }, actual);
    results.push({ id, structure: true, exact: JSON.stringify(actual) === JSON.stringify(cases[i].expected), actual, elapsedSeconds: (performance.now() - started) / 1000 });
  } catch (error) { results.push({ id, structure: false, exact: false, error: String(error) }); }
  await save('daily-recheck/summary.json', { finished: false, cases: cases.length, results }); console.log('rechecked', id, results.at(-1).exact);
}
await save('daily-recheck/summary.json', { finished: true, cases: cases.length, results });

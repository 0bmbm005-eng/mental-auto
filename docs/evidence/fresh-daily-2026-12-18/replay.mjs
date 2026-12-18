import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { isDeepStrictEqual } from 'node:util';
import assert from 'node:assert/strict';
import { buildAdviceDailyEvidence } from '../../../dist/index.js';

const local = name => new URL(name, import.meta.url);
const json = file => JSON.parse(readFileSync(file));
const plan = json(local('freeze.json'));
for (const name of ['cases.json', 'requests.json']) {
  assert.equal(createHash('sha256').update(readFileSync(local(name))).digest('hex'), plan.hashes[name]);
}
const cases = json(local('cases.json'));
const folder = process.argv[2];
function collect() {
  const load = name => json(folder + '/' + name + '.json');
  const { rows, model } = load('complete');
  const audit = load('audit');
  assert.deepEqual(audit.rows, rows);
  assert.equal(audit.model, model);
  assert.equal(audit.audit.length, 2 * plan.plannedRequests + 2);
  const events = audit.audit.flatMap(e => e.events ?? e.recent);
  assert.equal(events.filter(e => e.path === '/api/chat').length, plan.plannedRequests);
  const responses = rows.map(({ trial, id, arm }, i) => {
    const r = load('response-' + i);
    const data = JSON.parse(r.raw);
    assert.deepEqual([r.status, r.trial, r.id, r.arm, arm, data.model, data.done, data.done_reason],
      [200, trial, id, 'baseline', 'baseline', 'qwen3.5:9b', true, 'stop']);
    return { trial, id, content: data.message.content };
  });
  return { model, responses };
}
const result = folder ? collect() : json(local('results.json'));
assert.equal(result.responses.length, plan.plannedRequests);
const scores = cases.map(c => ({ id: c.id, sentences: c.expected.length, valid: 0, exact: 0 }));
for (const [i, r] of result.responses.entries()) {
  const j = i % cases.length, c = cases[j];
  assert.deepEqual([r.id, r.trial], [c.id, 1 + Math.floor(i / cases.length)]);
  let output;
  try {
    output = JSON.parse(r.content);
    buildAdviceDailyEvidence({ date: '2026-12-18', content: c.content }, output);
    scores[j].valid++;
  } catch (error) { console.log(r.id, r.trial, String(error)); continue; }
  if (isDeepStrictEqual(output, c.expected)) scores[j].exact++;
  else console.log(r.id, r.trial, output);
}
if (folder) writeFileSync(local('results.json'), JSON.stringify(result, null, 2)+'\n', {flag:'wx'});
console.table(scores);
if (scores.some(s => s.exact !== plan.trials)) process.exitCode = 1;

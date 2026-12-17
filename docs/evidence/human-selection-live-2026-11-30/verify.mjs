import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';
import { scoreAnnotationEvaluation } from '../../../dist/annotation-evaluation.js';
const read = name => readFile(new URL(name, import.meta.url), 'utf8');
const hashes = JSON.parse(await read('hashes.json'));
for (const [name, expected] of Object.entries(hashes)) {
  assert.equal(createHash('sha256').update(await read(name)).digest('hex'), expected, name);
}
const review = JSON.parse(await read('review.json'));
const scored = await scoreAnnotationEvaluation(new URL('actual', import.meta.url).pathname, review);
assert.deepEqual(scored, JSON.parse(await read('score.json')));
assert.equal(scored.transport, 'ollama');
assert.equal(scored.summary.cases, 16);
assert.equal(scored.manifest.completed, 48);
assert.equal(scored.manifest.trials, 3);
assert.equal(scored.manifest.validForScoring, true);
assert.equal(scored.summary.abstainedTrials, 0);
assert.equal(createHash('sha256').update(await read('model-manifest.json')).digest('hex'),
  '34f2ad9299a68690d6e7519d06a643457f48bb0da6728e8681224122ef617948');
const packet = JSON.parse(await read('actual/packet.json'));
for (const trial of scored.trials) for (let i = 0; i < trial.cases.length; i++) {
  const selected = trial.cases[i].selected;
  assert(selected, 'Every live result must contain a selection');
  assert.equal(Array.from(packet.cases[i].source).slice(selected.start, selected.end).join(''), selected.quote);
}
const failed = JSON.parse(await read('sandbox-failed/manifest.json'));
assert.equal(failed.validForScoring, false);
assert.notEqual(failed.status, 'completed');
await assert.rejects(scoreAnnotationEvaluation(new URL('sandbox-failed', import.meta.url).pathname, review), /incomplete or invalid/);
console.log(JSON.stringify({ verifiedSavedLiveOutputs: 48, summary: scored.summary,
  originalSandboxFailureRetained: true, modelCallsMadeByReplay: 0 }, null, 2));

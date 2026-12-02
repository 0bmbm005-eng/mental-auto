import { readFile } from 'node:fs/promises';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { generateCandidates } from '../../../dist/candidate-pipeline.js';
import { validateAnnotationReview } from '../../../dist/annotation-review.js';
import { bindPositionedSelection } from '../../../dist/positional-selection.js';
const read = name => readFile(new URL(name, import.meta.url), 'utf8');
const packetText = await read('packet.json');
const packet = JSON.parse(packetText);
const review = JSON.parse(await read('review.json'));
assert.equal(validateAnnotationReview(packetText, review).annotated, 16);
const before = JSON.parse(await read('before-preview.json'));
const after = JSON.parse(await read('after-preview.json'));
const bound = row => row.bound ?? JSON.parse(row.request.messages.find(m => m.role === 'user').content);
function coverage(rows) {
  assert.equal(rows.length, packet.cases.length);
  const seen = new Set();
  let covered = 0;
  for (const row of rows) {
    assert(['preview', 'abstain'].includes(row.status));
    assert(!seen.has(row.caseId)); seen.add(row.caseId);
    const input = packet.cases.find(c => c.caseId === row.caseId);
    assert(input);
    const b = bound(row);
    assert.deepEqual(b, bindPositionedSelection({ ...input, candidates: b.candidates }));
    const spans = review.items.find(item => item.caseId === row.caseId).spans;
    if (spans.some(s => b.candidates.some(c => s.start === c.start && s.end === c.end && s.quote === c.quote))) covered++;
  }
  return covered;
}
assert.equal(coverage(before), 15);
assert.equal(coverage(after), 16);
assert.deepEqual(before.filter(r => r.caseId !== 'n1'), after.filter(r => r.caseId !== 'n1'));
const generated = await generateCandidates(packet.cases);
for (let i = 0; i < generated.length; i++) {
  const candidates = generated[i].candidates.map(({ candidateId, quote, start, end }) => ({ candidateId, quote, start, end }));
  assert.deepEqual(candidates, bound(after[i]).candidates);
}
const files = JSON.parse(await read('hashes.json'));
for (const [name, expected] of Object.entries(files)) {
  assert.equal(createHash('sha256').update(await read(name)).digest('hex'), expected, name);
}
console.log('Saved input integrity and candidate coverage replay passed: 15/16 → 16/16; other 15 requests unchanged. No model selection accuracy measured.');

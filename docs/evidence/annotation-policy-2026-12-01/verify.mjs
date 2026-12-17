import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';
import { scoreAnnotationEvaluation } from '../../../dist/annotation-evaluation.js';
import { compareDecoratedSelections } from '../../../dist/annotation-decoration.js';
const read=async p=>JSON.parse(await readFile(new URL(p,import.meta.url),'utf8'));
const provenance=await read('provenance.json');
for(const [file,expected] of [['decorations.json',provenance.decorationsSha256],['accepted-review.json',provenance.acceptedReviewSha256],
  [provenance.originalReview,provenance.originalReviewSha256]])
  assert.equal(createHash('sha256').update(await readFile(new URL(file,import.meta.url))).digest('hex'),expected);
const run=fileURLToPath(new URL('../human-selection-live-2026-11-30/actual/',import.meta.url));
const packet=await readFile(new URL('../human-selection-live-2026-11-30/actual/packet.json',import.meta.url),'utf8');
const original=await scoreAnnotationEvaluation(run,await read(provenance.originalReview));
assert.equal(original.transport,'ollama');assert.equal(original.summary.passedAllThree,13);assert.equal(original.summary.determinate,16);
const accepted=await scoreAnnotationEvaluation(run,await read('accepted-review.json'));
const policy=await read('decorations.json');
const trials=accepted.trials.map(t=>compareDecoratedSelections(packet,t,policy));
function all(outcome,rows){return rows[0].cases.filter((c,i)=>rows.every(t=>t.cases[i].outcome===outcome)).length;}
assert.equal(accepted.summary.determinate,14);assert.equal(accepted.summary.passedAllThree,13);
assert.equal(all('match',trials),14);assert.equal(all('ambiguous-alternative-match',trials),2);
for(const trial of trials)assert.deepEqual(trial.summary,{determinate:14,matched:14,ambiguous:2,ambiguousMatched:2,abstained:0,errors:0,missing:0});
console.log(JSON.stringify({originalSingleReview:{matchedAllThree:13,determinate:16},
  acceptedPolicy:{singleSpanMatchedAllThree:14,singleSpanCases:14,alternativeMatchedAllThree:2,ambiguousCases:2},
  modelCalls:0,meaningQualityImprovementClaimed:false},null,2));

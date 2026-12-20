import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {isDeepStrictEqual} from 'node:util';
import {buildAdviceDailyEvidence} from '../../../dist/index.js';
const json = file => JSON.parse(readFileSync(new URL(file,import.meta.url)));
const cases = json('cases.json');
const result = json('results.json');
assert.equal(result.responses.length,48);
const scores = cases.map(c=>({id:c.id,baseline:0,variant:0}));
for(const [i,r] of result.responses.entries()){
  const index=Math.floor(i/2)%8, c=cases[index];
  const arm=i%2?'variant':'baseline';
  assert.deepEqual([r.id,r.arm,r.trial],[c.id,arm,Math.floor(i/16)+1]);
  const output=JSON.parse(r.content);
  buildAdviceDailyEvidence({content:c.content,date:'2026-12-17'},output);
  if(isDeepStrictEqual(output,c.expected)) scores[index][arm]++;
}
console.table(scores);
const stable = arm=>scores.slice(0,3).filter(s=>s[arm]===3).length;
console.log('adoption criteria met:',stable('variant')>stable('baseline') &&
  scores.every(s=>s.baseline!==3||s.variant===3));

import { readFile } from 'node:fs/promises';
import { runCli } from '../dist/index.js';
import { candidatePipeline, generateCandidates } from '../dist/candidate-pipeline.js';
import { focusSelection } from '../dist/selection-context.js';
import { fileURLToPath } from 'node:url';
const fixtures=JSON.parse(await readFile(new URL('../test/fixtures/candidate-selection/positioned.json',import.meta.url),'utf8'));
const result=await runCli(['--select-modifiers',fileURLToPath(new URL('../test/fixtures/candidate-selection/sources.json',import.meta.url))]);
const results=JSON.parse(result.adviceContent);
for(let i=0;i<results.length;i++){
 const result=results[i];
 if(result.status!=='preview')throw new Error('Unexpected preview status');
 const bound=JSON.parse(result.request.messages[1].content);
 if(JSON.stringify(bound)!==JSON.stringify(fixtures[i].request))throw new Error('Generator/protocol regression: '+bound.caseId);
}
console.log(`Real Python/Janome generation and positioned preview passed (${results.length} cases, no model calls)`);
const focusedResults=JSON.parse((await runCli(['--select-modifiers',fileURLToPath(new URL('../test/fixtures/candidate-selection/sources.json',import.meta.url)),'--focus-selection'])).adviceContent);
for(let i=0;i<focusedResults.length;i++){
 const row=focusedResults[i];
 if(row.status!=='preview'||JSON.stringify(row.bound)!==JSON.stringify(fixtures[i].request)||JSON.stringify(JSON.parse(row.request.messages[1].content))!==JSON.stringify(focusSelection(row.bound).focused))throw new Error('Focused request mismatch');
}
console.log(`Opt-in focused preview passed (${focusedResults.length} cases, no model accuracy claim)`);
const ud=JSON.parse(await readFile(new URL('../test/fixtures/candidate-selection/ud-boundaries.json',import.meta.url),'utf8'));
const followup=JSON.parse(await readFile(new URL('../test/fixtures/candidate-selection/ud-followup-boundaries.json',import.meta.url),'utf8'));
ud.cases.push(...followup.cases);
const generated=await generateCandidates(ud.cases.map(c=>c.input));
for(let i=0;i<generated.length;i++){
 const {expected,input,disposition}=ud.cases[i], result=generated[i], candidates=result.candidates;
 if(disposition==='review') {
   if(candidates.length||result.reviewRequired!==true||result.reasonCode!=='continuative_before_object_requires_review')
     throw new Error('Expected conservative review: '+input.caseId);
   continue;
 }
 if(candidates.length>8||!candidates.some(c=>c.quote===expected.quote&&c.start===expected.start&&c.end===expected.end))
   throw new Error('UD development boundary regression: '+input.caseId);
}
for (const [directory, resultFile] of [['scope-heldout', 'v13-development.json'], ['scope-validation', 'v13-validation.json']]) {
 const root = new URL(`../docs/evidence/ud-candidate-eval-2026-11-29/${directory}/`, import.meta.url);
 const inputs = JSON.parse(await readFile(new URL('inputs.json', root)));
 const gold = JSON.parse(await readFile(new URL('expected.PRIVATE.json', root)));
 const fixed = JSON.parse(await readFile(new URL(resultFile, root)));
 const actual = await generateCandidates(inputs);
 if (JSON.stringify(actual) !== JSON.stringify(fixed.generated)) throw new Error('New public boundary replay changed: '+directory);
 for (const g of actual) if (!g.candidates.some(c => c.quote === gold[g.caseId].quote && c.start === gold[g.caseId].start && c.end === gold[g.caseId].end))
   throw new Error('New public boundary lost: '+g.caseId);
 console.log(`${directory}: ${actual.length} public projection boundaries retained (CC BY-SA 4.0; no model calls)`);
}
const previews=await candidatePipeline(ud.cases.map(c=>c.input),true,{generate:async()=>generated});
for(let i=0;i<previews.length;i++){
 if(ud.cases[i].disposition==='review'){
  if(previews[i].status!=='abstain'||!previews[i].reviewRequired)throw new Error('Lost review metadata');
 }else if(previews[i].status!=='preview')throw new Error('Invalid external-source preview');
}
console.log(`External-source development regression passed (${ud.cases.length} cases; scope coverage and review tested separately; CC BY-SA 4.0)`);
let historicalCount=0;
for(const name of ['v6-development','cycle3-v6-heldout']){
 const root=new URL(`../docs/evidence/candidate-generation-iteration-2026-11-28/${name}/`,import.meta.url);
 const inputs=JSON.parse(await readFile(new URL('inputs.json',root),'utf8'));
 const expected=JSON.parse(await readFile(new URL('expected.PRIVATE.json',root),'utf8'));
 for(let offset=0;offset<inputs.length;offset+=100){
  const batch=inputs.slice(offset,offset+100),generated=await generateCandidates(batch);
  for(let i=0;i<batch.length;i++){
   const accepted=expected[batch[i].caseId].accepted,candidates=generated[i].candidates;
   const pass=accepted.length?accepted.some(g=>candidates.some(c=>c.quote===g.quote&&c.start===g.start&&c.end===g.end)):candidates.length===0;
   if(!pass)throw new Error('Historical synthetic regression: '+batch[i].caseId);
   historicalCount++;
  }
 }
}
console.log(`Historical synthetic generation regression passed (${historicalCount} cases; no model calls)`);

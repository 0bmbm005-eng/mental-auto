/** Offline scope/safety regression. Synthetic examples are development tests. */
import { mkdtemp, writeFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { candidatePipeline, generateCandidates } from '../dist/candidate-pipeline.js';
const source=(caseId,text,noun)=>{
 const start=Array.from(text.slice(0,text.indexOf(noun))).length;
 return {caseId,source:text,target:{mentionId:caseId+'-target',coreQuote:noun,start,end:start+Array.from(noun).length}};
};
const alternatives=[
 [source('place','港で荷物を運ぶ人を見た。','人'),['港で荷物を運ぶ','荷物を運ぶ']],
 [source('quote','「大丈夫だ」と思いもしない話を聞いた。','話'),['「大丈夫だ」と思いもしない','思いもしない']],
 [source('adverb','いつも納得のいく説明を求めた。','説明'),['いつも納得のいく','納得のいく']],
];
const generated=await generateCandidates(alternatives.map(([input])=>input));
for(let i=0;i<generated.length;i++)for(const quote of alternatives[i][1])
 if(!generated[i].candidates.some(c=>c.quote===quote))throw new Error('Lost scope alternative: '+quote);
const review=source('review','調査し原因を調べた。','原因');
let calls=0;
const results=await candidatePipeline([review],false,{post:async()=>{calls++;throw new Error('Review must not send');}});
if(calls||results[0].status!=='abstain'||!results[0].reviewRequired||results[0].reasonCode!=='continuative_before_object_requires_review')
 throw new Error('Unsafe forced selection');
for(const input of [source('past','調査した原因を調べた。','原因'),source('compound','走り方を変える。','方'),source('later','調査し原因を。次に調べる。','原因')]){
 const [result]=await generateCandidates([input]);
 if(result.reviewRequired)throw new Error('Review guard overreached: '+input.caseId);
}
const directory=await mkdtemp(join(tmpdir(),'mental-auto-scope-'));
try{
 const path=join(directory,'input.json');await writeFile(path,JSON.stringify([review]));
 const child=spawnSync(process.execPath,[fileURLToPath(new URL('../dist/index.js',import.meta.url)),'--select-modifiers',path],{encoding:'utf8'});
 if(child.status!==2||!JSON.parse(child.stdout)[0].reviewRequired)throw new Error('CLI must expose review via JSON and exit 2: '+child.stderr);
}finally{await rm(directory,{recursive:true,force:true});}
console.log('Scope alternatives, review/no-send, past/compound/sentence guards, CLI exit 2 passed (8 checks, no model calls)');

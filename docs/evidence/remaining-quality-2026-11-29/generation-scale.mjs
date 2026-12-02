/** Bounded offline generation benchmark; says nothing about model throughput. */
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {candidatePipeline} from '../../../dist/candidate-pipeline.js';
const root=new URL('./',import.meta.url);
const fixture=JSON.parse(await readFile(new URL('../../../test/fixtures/candidate-selection/positioned.json',root),'utf8'));
const inputs=Array.from({length:100},(_,i)=>{
 const {request}=fixture[i%fixture.length],prefix='別の記録です。\n'.repeat(80)+request.source+'\n',offset=Array.from(prefix).length;
 return {caseId:'batch-'+i,source:prefix+request.source,target:{...request.target,start:request.target.start+offset,end:request.target.end+offset}};
});
const bytes=JSON.stringify(inputs),rounds=[];
await writeFile(new URL('generation-scale-freeze.json',root),JSON.stringify({timeUTC:new Date().toISOString(),cases:100,rounds:3,inputSha256:createHash('sha256').update(bytes).digest('hex'),utf8Bytes:Buffer.byteLength(bytes),method:'Actual Python/Janome and positioned preview, no model calls, fixed long/repeated-source batch'},null,2)+'\n',{flag:'wx'});
for(let i=0;i<3;i++){
 const start=performance.now();let calls=0;
 const results=await candidatePipeline(inputs,true,{post:async()=>{calls++;throw new Error('Unexpected model call');}});
 if(results.length!==100||results.some(r=>r.status!=='preview')||calls)throw new Error('Batch protocol failure');
 for(let j=0;j<100;j++){
  const bound=JSON.parse(results[j].request.messages[1].content),gold=fixture[j%fixture.length].expected;
  const shift=inputs[j].target.start-fixture[j%fixture.length].request.target.start;
  if(!bound.candidates.some(c=>c.quote===gold.selectedQuote&&c.start===gold.start+shift&&c.end===gold.end+shift))throw new Error('Lost expected position');
 }
 rounds.push({index:i,cases:100,elapsedSeconds:(performance.now()-start)/1000});
}
const values=rounds.map(r=>r.elapsedSeconds).sort((a,b)=>a-b);
await writeFile(new URL('generation-scale.json',root),JSON.stringify({rounds,medianSeconds:values[1],allPositionChecksPassed:true,modelRequests:0,limitations:'One local environment and synthetic repeated sources; not model latency or general scaling'},null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify({rounds,medianSeconds:values[1]}));

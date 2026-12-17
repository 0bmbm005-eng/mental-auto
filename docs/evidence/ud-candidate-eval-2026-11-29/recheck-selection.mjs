// Fixed development recheck: one formerly missing candidate; do not overwrite v9 results.
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {candidatePipeline} from '../../../dist/candidate-pipeline.js';
const root=new URL('./',import.meta.url),out=new URL('selection-v10/',root);
await mkdir(out);const read=async p=>JSON.parse(await readFile(new URL(p,root),'utf8'));
const save=async(n,v)=>writeFile(new URL(n,out),JSON.stringify(v,null,2)+'\n');
const input=(await read('selection/inputs.json'))[3];
const preview=await candidatePipeline([input]);
await save('freeze.json',{timeUTC:new Date().toISOString(),maxRequests:1,noRetries:true,developmentRecheck:true,preview});
const results=await candidatePipeline([input],false,{post:async request=>{
 await save('request.json',request);const start=new Date().toISOString(),at=performance.now();
 const response=await fetch('http://127.0.0.1:11434/api/chat',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(request),signal:AbortSignal.timeout(300000)});
 const value=await response.json();await save('response.json',value);await save('meta.json',{start,end:new Date().toISOString(),elapsedSeconds:(performance.now()-at)/1000,httpStatus:response.status});
 if(!response.ok||!value.done||value.done_reason!=='stop')throw new Error('Incomplete response');return value.message.content;
}});
await save('results.json',results);const gold=(await read('final-heldout/expected.PRIVATE.json'))[input.caseId];
await save('summary.json',{cases:1,pass:results[0].status==='selected'&&results[0].selection.start===gold.start&&results[0].selection.end===gold.end,expected:gold});
console.log('Finished v10 development recheck');

// First four final-heldout inputs in corpus order, without filtering by gold/coverage.
import {readFile, writeFile, mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {candidatePipeline} from '../../../dist/candidate-pipeline.js';
const root=new URL('./',import.meta.url), out=new URL('selection/',root);
await mkdir(out,{recursive:true});
const save=async(name,value)=>writeFile(new URL(name,out),JSON.stringify(value,null,2)+'\n');
const inputs=JSON.parse(await readFile(new URL('final-heldout/inputs.json',root),'utf8')).slice(0,4);
const preview=await candidatePipeline(inputs);
await save('inputs.json',inputs); await save('preview.json',preview);
await save('freeze.json',{timeUTC:new Date().toISOString(),selection:'First four final-heldout cases, no result-based filter',requestsSha256:createHash('sha256').update(JSON.stringify(preview)).digest('hex'),maxRequests:4,noRetries:true});
await save('version.json',await (await fetch('http://127.0.0.1:11434/api/version')).json());
let i=0;
const results=await candidatePipeline(inputs,false,{post:async request=>{
 const index=i++, start=new Date().toISOString(), at=performance.now();
 await save(`${index}.request.json`,request);
 const response=await fetch('http://127.0.0.1:11434/api/chat',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(request),signal:AbortSignal.timeout(300000)});
 const body=await response.json();
 await save(`${index}.response.json`,body); await save(`${index}.meta.json`,{start,end:new Date().toISOString(),elapsedSeconds:(performance.now()-at)/1000,httpStatus:response.status});
 if(!response.ok||!body.done||body.done_reason!=='stop')throw new Error('Incomplete response');
 console.log(`Completed external selection ${index+1}/4`);
 return body.message.content;
}});
await save('results.json',results);
// Gold is read only after all fixed requests have completed.
const gold=JSON.parse(await readFile(new URL('final-heldout/expected.PRIVATE.json',root),'utf8'));
const rows=results.map(r=>({caseId:r.caseId,status:r.status,pass:r.status==='selected'&&r.selection.start===gold[r.caseId].start&&r.selection.end===gold[r.caseId].end,expected:gold[r.caseId],selected:r.selection}));
await save('summary.json',{cases:rows.length,pass:rows.filter(r=>r.pass).length,rows});

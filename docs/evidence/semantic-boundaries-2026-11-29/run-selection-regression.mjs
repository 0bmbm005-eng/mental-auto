import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {candidatePipeline} from '../../../dist/candidate-pipeline.js';
const root=new URL('./',import.meta.url),read=async n=>JSON.parse(await readFile(new URL(n,root),'utf8'));
if(!(await read('summary.json')).finished)throw new Error('Finish first comparison before regression');
for(const [n,h] of Object.entries((await read('selection-regression/freeze.json')).hashes))if(createHash('sha256').update(await readFile(new URL(n,root))).digest('hex')!==h)throw new Error('Changed fixed file: '+n);
const tags=await(await fetch('http://127.0.0.1:11434/api/tags')).json();
await mkdir(new URL('selection-regression/responses/',root));
const save=async(n,v)=>writeFile(new URL('selection-regression/'+n,root),JSON.stringify(v,null,2)+'\n');
await save('environment.json',{startedUTC:new Date().toISOString(),tags});
const previews=await read('selection-regression/previews.json'),expected=await read('selection-regression/expected.json');let count=0;
const results=await candidatePipeline(await read('selection-regression/inputs.json'),false,{
 generate:async()=>previews.map(r=>({caseId:r.caseId,candidates:r.bound.candidates})),
 post:async request=>{
  const i=count++,name=String(i+1).padStart(2,'0');if(i>=12||JSON.stringify(request)!==JSON.stringify(previews[i].request))throw new Error('Request changed');
  await save('responses/'+name+'.request.json',request);const started=performance.now();
  const response=await fetch('http://127.0.0.1:11434/api/chat',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(request),signal:AbortSignal.timeout(300000)});
  const raw=await response.text();await writeFile(new URL('selection-regression/responses/'+name+'.response.json',root),raw);
  await save('responses/'+name+'.meta.json',{status:response.status,elapsedSeconds:(performance.now()-started)/1000});
  const body=JSON.parse(raw);if(!response.ok||!body.done||body.done_reason!=='stop')throw new Error('Incomplete response');console.log('regression',name);return body.message.content;
 }
});
const rows=results.map((r,i)=>({caseId:r.caseId,status:r.status,pass:r.status==='selected'&&r.selection.selectedQuote===expected[i].selectedQuote&&r.selection.start===expected[i].start&&r.selection.end===expected[i].end,result:r}));
await save('summary.json',{finished:true,requests:count,passed:rows.filter(r=>r.pass).length,eligible:rows.every(r=>r.pass),rows});console.log('selection regression complete',rows.filter(r=>r.pass).length);

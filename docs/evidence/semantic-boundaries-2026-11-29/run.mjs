import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {buildAdviceDailyEvidence} from '../../../dist/index.js';
import {restoreSelection} from '../../../dist/selection-context.js';
const root=new URL('./',import.meta.url),read=async n=>JSON.parse(await readFile(new URL(n,root),'utf8'));
const save=async(n,v)=>writeFile(new URL(n,root),JSON.stringify(v,null,2)+'\n');
for(const [n,h] of Object.entries((await read('freeze.json')).hashes))if(createHash('sha256').update(await readFile(new URL(n,root))).digest('hex')!==h)throw new Error('Changed fixed file: '+n);
const version=await(await fetch('http://127.0.0.1:11434/api/version')).json(),tags=await(await fetch('http://127.0.0.1:11434/api/tags')).json();
await mkdir(new URL('responses/',root));await save('environment.json',{startedUTC:new Date().toISOString(),version,tags});
let count=0;
async function post(request,id){
 const prefix=String(++count).padStart(3,'0')+'-'+id;
 await save('responses/'+prefix+'.request.json',request);const started=performance.now();
 try{
  const response=await fetch('http://127.0.0.1:11434/api/chat',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(request),signal:AbortSignal.timeout(300000)});
  const raw=await response.text();await writeFile(new URL('responses/'+prefix+'.response.json',root),raw);
  const body=JSON.parse(raw);await save('responses/'+prefix+'.meta.json',{elapsedSeconds:(performance.now()-started)/1000,status:response.status});
  if(!response.ok||!body.done||body.done_reason!=='stop')throw new Error('Incomplete response');return body.message.content;
 }catch(error){await save('responses/'+prefix+'.error.json',{error:String(error)});throw error;}
}
const result={daily:[],selection:[],finished:false};
const gold=await read('daily-cases.json');
for(const row of await read('daily-requests.json')){
 try{const actual=JSON.parse(await post(row.request,'daily-'+row.id+'-'+row.arm)),expected=gold.find(g=>g.id===row.id);buildAdviceDailyEvidence({date:'2026-11-29',content:expected.content},actual);result.daily.push({id:row.id,arm:row.arm,structure:true,exact:JSON.stringify(actual)===JSON.stringify(expected.expected),actual});}
 catch(error){result.daily.push({id:row.id,arm:row.arm,structure:false,exact:false,error:String(error)});}
 await save('summary.json',result);console.log('daily',row.id,row.arm,result.daily.at(-1).exact);
}
for(const row of await read('selection-requests.json')){
 try{const content=await post(row.request,'selection-'+row.id);result.selection.push({id:row.id,content,selection:restoreSelection(row.context,content)});}
 catch(error){result.selection.push({id:row.id,error:String(error)});}
 await save('summary.json',result);console.log('selection',row.id);
}
const pairs=gold.map(g=>{const baseline=result.daily.find(r=>r.id===g.id&&r.arm==='baseline'),variant=result.daily.find(r=>r.id===g.id&&r.arm==='variant');return {id:g.id,baseline:baseline.exact,variant:variant.exact,regressed:baseline.exact&&!variant.exact,improved:!baseline.exact&&variant.exact};});
result.pairs=pairs;result.adoptDaily=pairs.every(p=>!p.regressed)&&pairs.some(p=>p.id.includes('negative-inference')&&p.improved);result.finished=true;result.requests=count;
await save('summary.json',result);console.log('finished',JSON.stringify({requests:count,adoptDaily:result.adoptDaily,regressed:pairs.filter(p=>p.regressed).length,improved:pairs.filter(p=>p.improved).length}));

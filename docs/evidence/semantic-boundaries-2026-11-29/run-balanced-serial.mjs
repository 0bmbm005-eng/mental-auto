import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {buildAdviceDailyEvidence} from '../../../dist/index.js';
const root=new URL('./',import.meta.url),read=async n=>JSON.parse(await readFile(new URL(n,root),'utf8'));
if(!(await read('selection-regression/summary.json')).finished)throw new Error('Finish selection regression before serial recovery');
const first=await read('summary.json');if(!first.finished||first.adoptDaily)throw new Error('First comparison must finish and reject before the balanced comparison');
for(const [n,h] of Object.entries((await read('balanced-serial/freeze.json')).hashes))if(createHash('sha256').update(await readFile(new URL(n,root))).digest('hex')!==h)throw new Error('Changed fixed file: '+n);
const tags=await(await fetch('http://127.0.0.1:11434/api/tags')).json();
const original=await read('environment.json');if(JSON.stringify(tags.models.map(m=>[m.name,m.digest]).sort())!==JSON.stringify(original.tags.models.map(m=>[m.name,m.digest]).sort()))throw new Error('Model digests changed');
await mkdir(new URL('balanced-serial/responses/',root));
const save=async(n,v)=>writeFile(new URL('balanced-serial/'+n,root),JSON.stringify(v,null,2)+'\n');
await save('environment.json',{startedUTC:new Date().toISOString(),tags});
const cases=await read('balanced-serial/cases.json'),all=[...cases.development,...cases.fresh],result={finished:false,results:[]};let count=0;
for(const row of await read('balanced-serial/requests.json')){
 const prefix=String(++count).padStart(3,'0')+'-'+row.id+'-'+row.arm;await save('responses/'+prefix+'.request.json',row.request);
 try{
  const response=await fetch('http://127.0.0.1:11434/api/chat',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(row.request),signal:AbortSignal.timeout(120000)});
  const raw=await response.text();await writeFile(new URL('balanced-serial/responses/'+prefix+'.response.json',root),raw);
  const body=JSON.parse(raw);if(!response.ok||!body.done||body.done_reason!=='stop')throw new Error('Incomplete response');
  const actual=JSON.parse(body.message.content),gold=all.find(g=>g.id===row.id);buildAdviceDailyEvidence({date:'2026-11-29',content:gold.content},actual);
  result.results.push({id:row.id,arm:row.arm,structure:true,exact:JSON.stringify(actual)===JSON.stringify(gold.expected),actual});
 }catch(error){result.results.push({id:row.id,arm:row.arm,structure:false,exact:false,error:String(error)});}
 await save('summary.json',result);console.log('balanced',row.id,row.arm,result.results.at(-1).exact);
}
result.pairs=all.map(g=>{const baseline=cases.development.some(d=>d.id===g.id)?first.daily.find(r=>r.id===g.id&&r.arm==='baseline'):result.results.find(r=>r.id===g.id&&r.arm==='baseline'),variant=result.results.find(r=>r.id===g.id&&r.arm==='variant');return {id:g.id,baseline:baseline.exact,variant:variant.exact,regressed:baseline.exact&&!variant.exact,improved:!baseline.exact&&variant.exact};});
result.adoptDaily=result.pairs.every(p=>!p.regressed)&&result.pairs.some(p=>p.id.includes('negative-inference')&&p.improved);result.finished=true;result.requests=count;await save('summary.json',result);console.log('balanced finished',result.adoptDaily);

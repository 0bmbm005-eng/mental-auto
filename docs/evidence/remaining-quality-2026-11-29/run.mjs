import {readFile,writeFile,mkdir,mkdtemp,rm} from 'node:fs/promises';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {createHash} from 'node:crypto';
import {parsePositionedSelection} from '../../../dist/positional-selection.js';
import {buildAdviceDailyEvidence,runCli} from '../../../dist/index.js';
const root=new URL('./',import.meta.url),read=async n=>JSON.parse(await readFile(new URL(n,root),'utf8'));
const save=async(n,v)=>writeFile(new URL(n,root),JSON.stringify(v,null,2)+'\n');
const frozen=await read('run-freeze.json');
for(const [name,hash] of Object.entries(frozen.hashes))if(createHash('sha256').update(await readFile(new URL(name,root))).digest('hex')!==hash)throw new Error('Changed freeze: '+name);
const originalFetch=globalThis.fetch;
// Preflight precedes all mutations, so a sandbox denial leaves no partial run.
const version=await (await originalFetch('http://127.0.0.1:11434/api/version')).json();
const tags=await (await originalFetch('http://127.0.0.1:11434/api/tags')).json();
await mkdir(new URL('responses/',root));await save('environment.json',{startedUTC:new Date().toISOString(),version,tags});
let count=0,phase='selection';
async function post(request,init={}){
 if(++count>60)throw new Error('Fixed maximum chat budget exceeded');
 const name=String(count).padStart(2,'0')+'-'+phase;
 await save(`responses/${name}.request.json`,request);
 const sentUTC=new Date().toISOString(),start=performance.now();
 try{
  const response=await originalFetch('http://127.0.0.1:11434/api/chat',{...init,method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(request),signal:AbortSignal.timeout(300000)});
  const raw=await response.text();await writeFile(new URL(`responses/${name}.response.json`,root),raw);
  await save(`responses/${name}.meta.json`,{sentUTC,receivedUTC:new Date().toISOString(),elapsedSeconds:(performance.now()-start)/1000,status:response.status});
  console.log('received',name);
  const body=JSON.parse(raw);if(!response.ok||!body.done||body.done_reason!=='stop')throw new Error('Incomplete response');
  return {body,raw,status:response.status};
 }catch(error){await save(`responses/${name}.error.json`,{error:String(error)});throw error;}
}
const summary={selection:[],daily:[],grounded:null,patterns:[],requests:0};
const persist=async()=>{summary.requests=count;await save('summary.json',summary);};
const selections=await read('selection-requests.json');
for(const item of selections){
 phase=item.id;
 try{const {body}=await post(item.request);const bound=JSON.parse(item.request.messages[1].content);const selection=parsePositionedSelection(bound,body.message.content);summary.selection.push({id:item.id,baseCaseId:item.baseCaseId,offset:item.offset??0,selection});}
 catch(error){summary.selection.push({id:item.id,error:String(error)});}
 await persist();
}
// Gold is read after every selection request, including both new fixed cases.
const knownGold=await read('../ud-candidate-eval-2026-11-29/v10-heldout/expected.PRIVATE.json'),freshGold=await read('public-expected.PRIVATE.json');
for(const row of summary.selection){const gold={...knownGold,...freshGold}[row.baseCaseId];row.projectedMatch=Boolean(row.selection&&row.selection.start===gold.start+row.offset&&row.selection.end===gold.end+row.offset);}
const baseline=summary.selection[0]?.selection;
summary.selectionConsistency=summary.selection.filter(r=>['repeat','renamed','long'].includes(r.id)).map(r=>({id:r.id,sameScope:Boolean(r.selection&&baseline&&r.selection.selectedQuote===baseline.selectedQuote&&r.selection.start-r.offset===baseline.start&&r.selection.end-r.offset===baseline.end)}));
const generated=await read('public-generation.json');
summary.publicCoverage=generated.map(r=>{const gold=freshGold[r.caseId];const candidates=r.request?JSON.parse(r.request.messages[1].content).candidates:[];return {caseId:r.caseId,status:r.status,reviewRequired:r.reviewRequired??false,projectedMatch:candidates.some(c=>c.start===gold.start&&c.end===gold.end)};});
await persist();
const requests=await read('daily-requests.json'),gold=await read('daily-expected.PRIVATE.json');
for(let repetition=0;repetition<2;repetition++)for(const item of requests){
 phase='daily-'+item.id+'-'+repetition;
 try{const {body}=await post(item.request);const actual=JSON.parse(body.message.content),expected=gold.find(g=>g.id===item.id);buildAdviceDailyEvidence({date:'2026-11-29',content:expected.content},actual);summary.daily.push({id:item.id,repetition,structure:true,pass:JSON.stringify(actual)===JSON.stringify(expected.expected),actual,rawContent:body.message.content});}
 catch(error){summary.daily.push({id:item.id,repetition,structure:false,pass:false,error:String(error)});}
 await persist();
}
globalThis.fetch=async(url,init)=>{
 if(String(url)!=='http://127.0.0.1:11434/api/chat')throw new Error('Unexpected endpoint');
 const result=await post(JSON.parse(init.body),init);return new Response(result.raw,{status:result.status});
};
async function withLogs(spec,fn){
 const folder=await mkdtemp(join(tmpdir(),'mental-remaining-'));
 try{await mkdir(join(folder,'logs'));for(let i=0;i<spec.days.length;i++)await writeFile(join(folder,'logs',spec.dates[i]+'.md'),spec.days[i]);return await fn(folder);}
 finally{await rm(folder,{recursive:true,force:true});}
}
try{
 const spec=await read('grounded-spec.json');phase='grounded';
 try{summary.grounded=await withLogs(spec,async folder=>{
  const result=JSON.parse((await runCli(['--advice','--advice-provider','ollama','--grounded-advice','--output-dir',folder])).adviceContent);
  const patterns=result.repeatedPatterns;const pass=patterns.length===1&&patterns[0].summary===spec.expectedPattern&&JSON.stringify(patterns[0].evidenceDates)===JSON.stringify(spec.dates)&&result.evidence.filter(e=>e.quote.includes('たい')).every(e=>e.kind==='wish');
  await save('grounded-output.json',result);return {pass,patterns};
 });}catch(error){summary.grounded={pass:false,error:String(error)};}await persist();
 for(const spec of await read('pattern-specs.json')){
  phase='pattern-'+spec.id;
  try{const result=await withLogs(spec,async folder=>JSON.parse((await runCli(['--advice','--advice-provider','ollama','--experimental-repeated-patterns','--output-dir',folder])).adviceContent));
   const canonical=value=>JSON.stringify([...value].sort((a,b)=>a.summary.localeCompare(b.summary)));
   summary.patterns.push({id:spec.id,pass:canonical(result.repeatedPatterns)===canonical(spec.expected),actual:result.repeatedPatterns});await save('pattern-'+spec.id+'-output.json',result);
  }catch(error){summary.patterns.push({id:spec.id,pass:false,error:String(error)});}await persist();
 }
}finally{globalThis.fetch=originalFetch;}
summary.finishedUTC=new Date().toISOString();await persist();console.log('All fixed stages finished');

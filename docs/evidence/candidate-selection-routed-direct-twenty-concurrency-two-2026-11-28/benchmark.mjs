import {readFileSync,writeFileSync,mkdirSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {parseSelection,validateSelectionInput} from '../../../dist/candidate-selection.js';
import {selectPrefixRole} from './prefix-role.mjs';
const root=new URL('./',import.meta.url);
const read=f=>JSON.parse(readFileSync(new URL(f,root)));
const save=(f,x)=>writeFileSync(new URL(f,root),JSON.stringify(x,null,2)+'\n');
for(const [f,h] of Object.entries(read('frozen-hashes.json')))if(createHash('sha256').update(readFileSync(new URL(f,root))).digest('hex')!==h)throw Error('Frozen artifact changed: '+f);
const dependency=read('execution-dependencies.json');
if(process.version!==dependency.nodeVersion||createHash('sha256').update(readFileSync(new URL('../../../dist/candidate-selection.js',root))).digest('hex')!==dependency.validationModuleSha256)throw Error('Execution dependency changed');
save('execution-environment.json',{nodeVersion:process.version,validationModuleSha256:dependency.validationModuleSha256});
const primary=read('requests.json'),fallback=read('fallback-requests.json'),gold=read('expected.PRIVATE.json'),chains=read('chains.json'),plan=read('planned-runs.json');
const wires={};
for(const key of plan.caseKeys){
 const a=validateSelectionInput(primary[key]),b=validateSelectionInput(fallback[key]);
 if(JSON.stringify(a)!==JSON.stringify(b))throw Error('Stage inputs differ');
 wires[key]={primary:JSON.stringify(primary[key]),fallback:JSON.stringify(fallback[key])};
}
save('request-wire-hashes.json',Object.fromEntries(plan.caseKeys.map(k=>[k,Object.fromEntries(Object.entries(wires[k]).map(([s,w])=>[s,createHash('sha256').update(w).digest('hex')]))])));
const runs=[...plan.warmups.map(r=>({...r,key:'warmup-'+r.method,warmup:true})),...plan.measuredRuns.map(r=>({...r,warmup:false}))],all=[];
async function runSet(run){
 if(existsSync(new URL(run.key+'/',root)))throw Error('Do not rerun '+run.key);
 mkdirSync(new URL(run.key+'/',root));const rows=[],groups=[];
 async function one(key,index){
  const dir=run.key+'/'+key;mkdirSync(new URL(dir+'/',root));
  const q=primary[key],input=validateSelectionInput(q),target=input.nounMentions.find(m=>m.mentionId===input.selectionTargetId),stages=[];
  let usedFallback=false,selection=null,error=null,ok=false;
  async function stage(label){
   const wire=wires[key][label];writeFileSync(new URL(dir+'/'+label+'.request.json',root),wire);
   const item={stage:label,wireSha256:createHash('sha256').update(wire).digest('hex'),sendUtc:new Date().toISOString(),sendMonotonicMs:performance.now(),responseReceived:false,complete:false};stages.push(item);
   try{
    const response=await fetch('http://127.0.0.1:11435/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:wire,signal:AbortSignal.timeout(240000)});
    const text=await response.text();item.receiveMonotonicMs=performance.now();item.receiveUtc=new Date().toISOString();item.responseReceived=true;item.status=response.status;
    writeFileSync(new URL(dir+'/'+label+'.response.raw.json',root),text);
    const raw=JSON.parse(text);
    item.promptTokens=raw.prompt_eval_count;item.outputTokens=raw.eval_count;
    item.complete=response.ok&&raw.done===true&&raw.done_reason==='stop'&&raw.prompt_eval_count>0&&raw.prompt_eval_count<32768&&raw.eval_count<4096;
    if(!item.complete)throw Error('Incomplete response; no retry');
    writeFileSync(new URL(dir+'/'+label+'.content.raw.txt',root),raw.message.content);
    return JSON.parse(raw.message.content);
   }catch(e){item.error=e instanceof Error?e.message:String(e);throw e;}
   finally{item.settledMonotonicMs=performance.now();item.settledUtc=new Date().toISOString();item.wallSeconds=((item.receiveMonotonicMs??item.settledMonotonicMs)-item.sendMonotonicMs)/1000;save(dir+'/'+label+'.completion.json',item);}
  }
  try{
   const value=await stage('primary');selection=parseSelection(q,JSON.stringify(value));const mismatch=selection.end!==target.start;
   save(dir+'/trigger.json',{selectedEnd:selection.end,targetStart:target.start,positionMismatch:mismatch,fallbackTriggered:mismatch,usesExpectedAnswer:false});
   if(mismatch){usedFallback=true;const roles=await stage('fallback');const trace=selectPrefixRole(input,roles,chains[key.slice(0,-6)]);save(dir+'/selection-trace.json',trace);selection=parseSelection(q,JSON.stringify(trace.selection));}
   if(selection.end!==target.start)throw Error('Selected quote does not end at target noun');
   ok=true;
  }catch(e){error=e instanceof Error?e.message:String(e);}
  const expected=gold[key];const pass=ok&&selection.selectedQuote===expected.expectedQuote&&selection.start===expected.expectedSpan[0]&&selection.end===expected.expectedSpan[1];
  const row={key,caseId:input.sourceId,position:index+1,ok,selection,error,pass,usedFallback,requestsSent:stages.length,stages};rows[index]=row;save(dir+'/evaluation.json',row);
  save('run-progress.json',{phase:'running',run:run.key,method:run.method,warmup:run.warmup,completedCases:rows.filter(Boolean).length,plannedCases:plan.caseKeys.length,pass:rows.filter(Boolean).filter(r=>r.pass).length,adopted:false});
  return row;
 }
 for(let i=0;i<plan.caseKeys.length;i+=run.concurrency){
  const keys=plan.caseKeys.slice(i,i+run.concurrency);const group=await Promise.all(keys.map((k,j)=>one(k,i+j)));
  const stages=group.flatMap(r=>r.stages);const first=Math.min(...stages.map(t=>t.sendMonotonicMs)),last=Math.max(...stages.map(t=>t.receiveMonotonicMs??t.settledMonotonicMs));
  const primaries=group.map(r=>r.stages[0]);const overlap=primaries.length===2&&primaries.every(t=>t.responseReceived)?(Math.min(...primaries.map(t=>t.receiveMonotonicMs))-Math.max(...primaries.map(t=>t.sendMonotonicMs)))/1000:null;
  groups.push({caseKeys:keys,beginUtc:stages.find(t=>t.sendMonotonicMs===first).sendUtc,completeUtc:stages.find(t=>(t.receiveMonotonicMs??t.settledMonotonicMs)===last).receiveUtc??stages.find(t=>(t.receiveMonotonicMs??t.settledMonotonicMs)===last).settledUtc,clientPrimaryOverlapSeconds:overlap,allResponsesReceived:stages.every(t=>t.responseReceived)});
  if(stages.some(t=>!t.responseReceived)){save(run.key+'/partial-evaluation.json',{run,rows:rows.filter(Boolean),groups,transportFailure:true});throw Error('Transport failure; stop further sends without retry');}
 }
 const stages=rows.flatMap(r=>r.stages),first=Math.min(...stages.map(t=>t.sendMonotonicMs)),last=Math.max(...stages.map(t=>t.receiveMonotonicMs));
 const result={runKey:run.key,method:run.method,warmup:run.warmup,concurrency:run.concurrency,cases:rows,groups,firstSendMonotonicMs:first,lastReceiveMonotonicMs:last,wallSeconds:(last-first)/1000,allResponsesReceived:true,pass:rows.filter(r=>r.pass).length,httpRequests:stages.length};
 save(run.key+'/evaluation.json',result);all.push(result);save('results.json',all);
 console.log(JSON.stringify({run:run.key,warmup:run.warmup,pass:result.pass,cases:rows.length,wallSeconds:result.wallSeconds,httpRequests:result.httpRequests}));
}
for(const run of runs)await runSet(run);
save('run-progress.json',{phase:'finished',completedRuns:all.length,measuredRuns:all.filter(r=>!r.warmup).length,adopted:false});

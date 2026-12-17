import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { selectCandidates, validateSelectionInput } from '../../../dist/candidate-selection.js';
const root = new URL('./', import.meta.url);
const read = p => JSON.parse(readFileSync(new URL(p,root),'utf8'));
const save = (p,v) => writeFileSync(new URL(p,root),JSON.stringify(v,null,2)+'\n');
const requests=read('requests.json'), gold=read('expected.PRIVATE.json');
for(const [id,r] of Object.entries(requests)) {

 const u=validateSelectionInput(r),g=gold[id];
 if(Array.from(u.quote).slice(...g.expectedSpan).join('')!==g.expectedQuote) throw Error('Gold span mismatch');
}
save('preflight.json',{sameBodiesBothMethods:true,codepointSpansChecked:true,order:Object.keys(requests),serverParallel:2,sequence:[['A','B'],['B','A'],['A','B']],warmupExcluded:true});
const frozen=read('frozen.json');
for(const [file,hash] of Object.entries(frozen.hashes)) if(createHash('sha256').update(readFileSync(new URL(file,root))).digest('hex')!==hash) throw Error('Frozen input changed');
const sets=[];
async function run(label,mode) {
 const folder=`${label}/${mode}`;mkdirSync(new URL(folder+'/',root),{recursive:true});
 const timings=[];let first;
 const results=await selectCandidates(Object.values(requests),mode==='A'?1:2,async request=>{
  const input=JSON.parse(request.messages.find(m=>m.role==='user').content),id=input.sourceId;
  const path=`${folder}/${id}`;mkdirSync(new URL(path+'/',root),{recursive:true});save(path+'/request.json',request);
  const start=performance.now(),sendUtc=new Date().toISOString();first??=start;
  try {
   const response=await fetch('http://127.0.0.1:11435/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(request),signal:AbortSignal.timeout(120000)});
   const text=await response.text(),end=performance.now();
   writeFileSync(new URL(path+'/response.raw.json',root),text);
   timings.push({id,sendUtc,completeUtc:new Date().toISOString(),start,end});
   const raw=JSON.parse(text);
   const complete=response.ok&&raw.done===true&&raw.done_reason==='stop'&&raw.prompt_eval_count>0&&raw.prompt_eval_count<32768&&raw.eval_count<512;
   save(path+'/completion.json',{complete,status:response.status,promptTokens:raw.prompt_eval_count,outputTokens:raw.eval_count});
   if(!complete)throw Error('Incomplete response');return raw.message.content;
  }catch(e){save(path+'/error.json',{error:String(e)});throw e;}
 });
 const elapsed=(Math.max(...timings.map(t=>t.end))-first)/1000;
 const bySource=Object.fromEntries(Object.entries(requests).map(([id,r])=>[JSON.parse(r.messages[1].content).sourceId,gold[id]]));
 const scored=results.map(r=>({...r,pass:r.ok&&r.selection.selectedQuote===bySource[r.caseId].expectedQuote&&r.selection.start===bySource[r.caseId].expectedSpan[0]&&r.selection.end===bySource[r.caseId].expectedSpan[1]}));
 const row={label,mode,seconds:elapsed,passCount:scored.filter(r=>r.pass).length,results:scored,timings};
 save(folder+'/evaluation.json',row);console.log(label,mode,elapsed,row.passCount+'/4');return row;
}
for(const m of ['A','B'])await run('warmup',m);
for(const [i,seq] of [['A','B'],['B','A'],['A','B']].entries())for(const m of seq)sets.push(await run(`set-${i+1}`,m));
const summary={};for(const m of ['A','B']){const rows=sets.filter(r=>r.mode===m),times=rows.map(r=>r.seconds);summary[m]={passCount:rows.reduce((n,r)=>n+r.passCount,0),times,median:[...times].sort((a,b)=>a-b)[1],range:Math.max(...times)-Math.min(...times)};}
summary.saving=summary.A.median-summary.B.median;summary.savingPercent=100*summary.saving/summary.A.median;summary.maxRange=Math.max(summary.A.range,summary.B.range);save('summary.json',summary);

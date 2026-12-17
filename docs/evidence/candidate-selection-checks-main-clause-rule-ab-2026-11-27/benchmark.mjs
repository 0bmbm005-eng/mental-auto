import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { selectCandidates } from '../../../dist/candidate-selection.js';
const root=new URL('./',import.meta.url);
const read=p=>JSON.parse(readFileSync(new URL(p,root),'utf8'));
const save=(p,obj)=>writeFileSync(new URL(p,root),JSON.stringify(obj,null,2)+'\n');
for(const [file,hash] of Object.entries(read('frozen-hashes.json')))if(createHash('sha256').update(readFileSync(new URL(file,root))).digest('hex')!==hash)throw Error('Frozen file changed');
const requests=read('requests.json'),gold=read('expected.PRIVATE.json'),rows=[];
for(const [variant,request] of Object.entries(requests)) {
 if(existsSync(new URL(variant+'/',root)))throw Error('No repeat attempts');
 mkdirSync(new URL(variant+'/',root));save(variant+'/request.json',request);


 const group=read('preflight.json').groups[variant];
 if(group==='validation' && rows.filter(r=>read('preflight.json').groups[r.variant]==='gate-binding').some(r=>!r.pass)){save('gate.json',{passed:false});break;}
 const caseId=variant.split('-')[0],start=performance.now(),sendUtc=new Date().toISOString();
 const results=await selectCandidates([request],1,async body=>{
  const response=await fetch('http://127.0.0.1:11435/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal:AbortSignal.timeout(120000)});
  const text=await response.text();writeFileSync(new URL(variant+'/response.raw.json',root),text);
  const raw=JSON.parse(text);const complete=response.ok&&raw.done===true&&raw.done_reason==='stop'&&raw.prompt_eval_count>0&&raw.prompt_eval_count<32768&&raw.eval_count<512;
  save(variant+'/completion.json',{complete,status:response.status,promptTokens:raw.prompt_eval_count,outputTokens:raw.eval_count});
  if(!complete)throw Error('Incomplete response');writeFileSync(new URL(variant+'/content.raw.txt',root),raw.message.content);
  if(!body.format.properties.candidateChecks)return raw.message.content;
  const u=JSON.parse(body.messages.find(m=>m.role==='user').content),v=JSON.parse(raw.message.content);
  if(!v||Object.keys(v).sort().join(',')!=='candidateChecks,mentionId,selectedQuote'||!Array.isArray(v.candidateChecks)||v.candidateChecks.length!==u.candidateQuotes.length)throw Error('Invalid candidate checks');
  for(let i=0;i<v.candidateChecks.length;i++){const c=v.candidateChecks[i];if(!c||Object.keys(c).sort().join(',')!=='includesMainClause,modifiesTarget,omitsModifier,quote'||c.quote!==u.candidateQuotes[i]||['modifiesTarget','omitsModifier','includesMainClause'].some(k=>typeof c[k]!=='boolean'))throw Error('Invalid check type/order');}
  return JSON.stringify({mentionId:v.mentionId,selectedQuote:v.selectedQuote});
 });
 const result=results[0],g=gold[variant];
 const row={variant,...result,pass:result.ok&&result.selection.selectedQuote===g.expectedQuote&&result.selection.start===g.expectedSpan[0]&&result.selection.end===g.expectedSpan[1],sendUtc,completeUtc:new Date().toISOString(),wallSeconds:(performance.now()-start)/1000};
 rows.push(row);save(variant+'/evaluation.json',row);save('results.json',rows);console.log(JSON.stringify(row));
}

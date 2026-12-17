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


 const caseId=variant.split('-')[0],start=performance.now(),sendUtc=new Date().toISOString();
 const results=await selectCandidates([request],1,async body=>{
  const response=await fetch('http://127.0.0.1:11435/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal:AbortSignal.timeout(120000)});
  const text=await response.text();writeFileSync(new URL(variant+'/response.raw.json',root),text);
  const raw=JSON.parse(text);const complete=response.ok&&raw.done===true&&raw.done_reason==='stop'&&raw.prompt_eval_count>0&&raw.prompt_eval_count<32768&&raw.eval_count<512;
  save(variant+'/completion.json',{complete,status:response.status,promptTokens:raw.prompt_eval_count,outputTokens:raw.eval_count});
  if(!complete)throw Error('Incomplete response');writeFileSync(new URL(variant+'/content.raw.txt',root),raw.message.content);if(variant.endsWith('-ranking')) {
   const value=JSON.parse(raw.message.content),input=JSON.parse(body.messages[1].content),ranked=value.rankedQuotes;
   if(Object.keys(value).length!==2||value.mentionId!==input.selectionTargetId||!Array.isArray(ranked)||ranked.length!==input.candidateQuotes.length||new Set(ranked).size!==ranked.length||!ranked.every(q=>input.candidateQuotes.includes(q)))throw Error('Invalid full ranking');
   const adapted={mentionId:value.mentionId,selectedQuote:ranked[0]};save(variant+'/adapted-selection.json',adapted);return JSON.stringify(adapted);
  }if(variant.endsWith('-ranking')) {
   const input=JSON.parse(body.messages.find(m=>m.role==='user').content),v=JSON.parse(raw.message.content);
   const valid=!!v && typeof v==='object' && !Array.isArray(v) && Object.keys(v).length===2 && v.mentionId===input.selectionTargetId && Array.isArray(v.rankedQuotes) && v.rankedQuotes.length===input.candidateQuotes.length && new Set(v.rankedQuotes).size===input.candidateQuotes.length && v.rankedQuotes.every(q=>input.candidateQuotes.includes(q));
   save(variant+'/ranking-validation.json',{valid,rankedQuotes:v?.rankedQuotes??null});
   if(!valid)throw Error('Invalid full ranking');
   const adapted={mentionId:v.mentionId,selectedQuote:v.rankedQuotes[0]};save(variant+'/adapted-selection.json',adapted);return JSON.stringify(adapted);
  }
  return raw.message.content;
 });
 const result=results[0],g=gold[variant];
 const row={variant,...result,pass:result.ok&&result.selection.selectedQuote===g.expectedQuote&&result.selection.start===g.expectedSpan[0]&&result.selection.end===g.expectedSpan[1],sendUtc,completeUtc:new Date().toISOString(),wallSeconds:(performance.now()-start)/1000};
 rows.push(row);save(variant+'/evaluation.json',row);save('results.json',rows);console.log(JSON.stringify(row));
}

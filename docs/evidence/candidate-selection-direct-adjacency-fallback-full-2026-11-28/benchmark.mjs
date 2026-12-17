import {selectPrefixRole} from './prefix-role.mjs';
import {readFileSync,writeFileSync,mkdirSync,existsSync} from 'node:fs';import {createHash} from 'node:crypto';import {parseSelection,selectCandidates} from '../../../dist/candidate-selection.js';
const root=new URL('./',import.meta.url),read=f=>JSON.parse(readFileSync(new URL(f,root))),save=(f,x)=>writeFileSync(new URL(f,root),JSON.stringify(x,null,2)+'\n');
for(const [f,h] of Object.entries(read('frozen-hashes.json')))if(createHash('sha256').update(readFileSync(new URL(f,root))).digest('hex')!==h)throw Error('Frozen file changed');
const fs=read('fallback-requests.json'),qs=read('requests.json'),gold=read('expected.PRIVATE.json'),rows=[];
function validRanking(input,v){return !!v&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(v).length===2&&v.mentionId===input.selectionTargetId&&Array.isArray(v.rankedQuotes)&&v.rankedQuotes.length===input.candidateQuotes.length&&new Set(v.rankedQuotes).size===input.candidateQuotes.length&&v.rankedQuotes.every(q=>input.candidateQuotes.includes(q));}
for(const [key,request] of Object.entries(qs)){
 if(existsSync(new URL(key+'/',root)))throw Error('Do not rerun');mkdirSync(new URL(key+'/',root));const input=JSON.parse(request.messages.find(x=>x.role==='user').content),begin=performance.now(),sendUtc=new Date().toISOString();let sent=0,usedFallback=false;
 async function stage(body,label){save(key+'/'+label+'.request.json',body);sent++;const started=new Date().toISOString(),start=performance.now();const response=await fetch('http://127.0.0.1:11435/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal:AbortSignal.timeout(240000)});const txt=await response.text();writeFileSync(new URL(key+'/'+label+'.response.raw.json',root),txt);const raw=JSON.parse(txt),complete=response.ok&&raw.done===true&&raw.done_reason==='stop'&&raw.prompt_eval_count>0&&raw.prompt_eval_count<32768&&raw.eval_count<4096;save(key+'/'+label+'.completion.json',{complete,status:response.status,promptTokens:raw.prompt_eval_count,outputTokens:raw.eval_count,sendUtc:started,completeUtc:new Date().toISOString(),wallSeconds:(performance.now()-start)/1000});if(!complete)throw Error('Incomplete response; no fallback');writeFileSync(new URL(key+'/'+label+'.content.raw.txt',root),raw.message.content);let value;try{value=JSON.parse(raw.message.content);}catch{value=null;}return value;}
 const results=await selectCandidates([request],1,async body=>{
 const value=await stage(body,'primary');const selected=parseSelection(body,JSON.stringify(value));
 const target=input.nounMentions.find(m=>m.mentionId===input.selectionTargetId);const mismatch=selected.end!==target.start;
 save(key+'/trigger.json',{selectedEnd:selected.end,targetStart:target.start,positionMismatch:mismatch,fallbackTriggered:mismatch,usesExpectedAnswer:false});
 if(!mismatch)return JSON.stringify(value);
 usedFallback=true;const roles=await stage(fs[key],'fallback');const trace=selectPrefixRole(input,roles,read('chains.json')[key.slice(0,-6)]);save(key+'/selection-trace.json',trace);
 const fallbackSelection=parseSelection(body,JSON.stringify(trace.selection));if(fallbackSelection.end!==target.start)throw Error('Fallback is not adjacent to target');
 return JSON.stringify(trace.selection);
 });
 const result=results[0],g=gold[key],pass=result.ok&&result.selection.selectedQuote===g.expectedQuote&&result.selection.start===g.expectedSpan[0]&&result.selection.end===g.expectedSpan[1],row={variant:key,...result,pass,requestsSent:sent,usedFallback,sendUtc,completeUtc:new Date().toISOString(),wallSeconds:(performance.now()-begin)/1000};rows.push(row);save(key+'/evaluation.json',row);save('results.json',rows);console.log(JSON.stringify(row));if(!pass){save("early-stop.json",{executed:rows.length,planned:Object.keys(qs).length,failedKey:key});break;}
}

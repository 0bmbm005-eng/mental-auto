import {readFileSync,writeFileSync,mkdirSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {selectCandidates} from '../../../dist/candidate-selection.js';
const root=new URL('./',import.meta.url),read=f=>JSON.parse(readFileSync(new URL(f,root),'utf8')),save=(f,v)=>writeFileSync(new URL(f,root),JSON.stringify(v,null,2)+'\n');
for(const [f,h] of Object.entries(read('frozen-hashes.json')))if(createHash('sha256').update(readFileSync(new URL(f,root))).digest('hex')!==h)throw Error('Frozen file changed');
const requests=read('requests.json'),gold=read('expected.PRIVATE.json'),sets=[];
for(const label of read('preflight.json').schedule){
 if(existsSync(new URL(label+'/',root)))throw Error('Do not repeat');mkdirSync(new URL(label+'/',root));
 const method=label.endsWith('A')?'A':'B',warmup=label.startsWith('warm'),timing={},start=performance.now(),startUtc=new Date().toISOString();
 const results=await selectCandidates(Object.values(requests),method==='A'?1:2,async body=>{
  const cid=JSON.parse(body.messages.find(m=>m.role==='user').content).sourceId;
  save(label+'/'+cid+'.request.json',body);const sent=performance.now();timing[cid]={sentUtc:new Date().toISOString(),sentOffsetMs:sent-start};
  const response=await fetch('http://127.0.0.1:11435/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal:AbortSignal.timeout(120000)});const text=await response.text();timing[cid].completeOffsetMs=performance.now()-start;timing[cid].completeUtc=new Date().toISOString();
  writeFileSync(new URL(label+'/'+cid+'.response.raw.json',root),text);const raw=JSON.parse(text);const complete=response.ok&&raw.done&&raw.done_reason==='stop'&&raw.prompt_eval_count>0&&raw.prompt_eval_count<32768&&raw.eval_count<512;save(label+'/'+cid+'.completion.json',{complete,status:response.status,promptTokens:raw.prompt_eval_count,outputTokens:raw.eval_count});if(!complete)throw Error('Incomplete response');writeFileSync(new URL(label+'/'+cid+'.content.raw.txt',root),raw.message.content);return raw.message.content;
 });
 const durationSeconds=(performance.now()-start)/1000;
 const evaluation=results.map(r=>{const g=gold[r.caseId];return {...r,pass:r.ok&&r.selection.selectedQuote===g.expectedQuote&&r.selection.start===g.expectedSpan[0]&&r.selection.end===g.expectedSpan[1]};});
 const overlaps=method==='B'?[['O1','O2'],['O3','O4']].map(pair=>({pair,overlap:Math.max(...pair.map(c=>timing[c].sentOffsetMs))<Math.min(...pair.map(c=>timing[c].completeOffsetMs))})):[];
 const row={label,method,warmup,startUtc,durationSeconds,timing,overlaps,evaluation};save(label+'/evaluation.json',row);sets.push(row);save('results.json',sets);console.log(JSON.stringify({label,durationSeconds,pass:evaluation.filter(r=>r.pass).length,overlaps}));
}

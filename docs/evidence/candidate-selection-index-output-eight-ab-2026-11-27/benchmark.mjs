import {readFileSync,writeFileSync,mkdirSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
const root=new URL('./',import.meta.url),read=f=>JSON.parse(readFileSync(new URL(f,root),'utf8')),save=(f,v)=>writeFileSync(new URL(f,root),JSON.stringify(v,null,2)+'\n');
for(const [f,h] of Object.entries(read('frozen-hashes.json')))if(createHash('sha256').update(readFileSync(new URL(f,root))).digest('hex')!==h)throw Error('Frozen input changed');
const rows=[],gold=read('expected.PRIVATE.json');
for(const [variant,q] of Object.entries(read('requests.json'))){
 if(existsSync(new URL(variant+'/',root)))throw Error('No retries');mkdirSync(new URL(variant+'/',root));save(variant+'/request.json',q);
 const start=performance.now(),sendUtc=new Date().toISOString(),d=JSON.parse(q.messages[1].content),g=gold[variant];let selection=null,error=null,complete=false;
 try{
  const response=await fetch('http://127.0.0.1:11435/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(q),signal:AbortSignal.timeout(120000)});
  const text=await response.text();writeFileSync(new URL(variant+'/response.raw.json',root),text);const raw=JSON.parse(text);complete=response.ok&&raw.done===true&&raw.done_reason==='stop'&&raw.prompt_eval_count>0&&raw.prompt_eval_count<32768&&raw.eval_count<512;save(variant+'/completion.json',{complete,status:response.status,promptTokens:raw.prompt_eval_count,outputTokens:raw.eval_count});if(!complete)throw Error('Incomplete');
  writeFileSync(new URL(variant+'/content.raw.txt',root),raw.message.content);const parsed=JSON.parse(raw.message.content),indexMode=variant.endsWith('-index');
  if(Object.keys(parsed).sort().join(',')!==(indexMode?'candidateIndex,mentionId':'mentionId,selectedQuote'))throw Error('Unexpected keys');
  if(parsed.mentionId!==d.selectionTargetId)throw Error('Wrong target');
  let rank;if(indexMode){rank=parsed.candidateIndex;if(!Number.isInteger(rank)||rank<1||rank>d.candidateQuotes.length)throw Error('Invalid index');}else{rank=d.candidateQuotes.indexOf(parsed.selectedQuote)+1;if(!rank)throw Error('Invalid quote');}
  const selectedQuote=d.candidateQuotes[rank-1],chars=Array.from(d.quote),at=chars.join('').indexOf(selectedQuote);const cpStart=Array.from(d.quote.slice(0,at)).length;
  selection={mentionId:parsed.mentionId,selectedQuote,start:cpStart,end:cpStart+Array.from(selectedQuote).length,rank};
 }catch(e){error=String(e);}
 const pass=complete&&!error&&selection.selectedQuote===g.expectedQuote&&selection.start===g.expectedSpan[0]&&selection.end===g.expectedSpan[1];
 const row={variant,caseId:variant.split('-')[0],ok:!error,selection,error,pass,sendUtc,completeUtc:new Date().toISOString(),wallSeconds:(performance.now()-start)/1000};rows.push(row);save(variant+'/evaluation.json',row);save('results.json',rows);console.log(JSON.stringify(row));
}

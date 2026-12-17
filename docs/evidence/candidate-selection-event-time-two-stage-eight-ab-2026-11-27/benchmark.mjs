import {readFileSync,writeFileSync,mkdirSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
const root=new URL('./',import.meta.url),read=f=>JSON.parse(readFileSync(new URL(f,root),'utf8')),save=(f,v)=>writeFileSync(new URL(f,root),JSON.stringify(v,null,2)+'\n');
for(const [f,h] of Object.entries(read('frozen-hashes.json')))if(createHash('sha256').update(readFileSync(new URL(f,root))).digest('hex')!==h)throw Error('Frozen file changed');
const controls=read('requests.json'),first=read('stage1-requests.json'),second=read('stage2-templates.json'),gold=read('expected.PRIVATE.json'),rows=[];
const keys=(o,want)=>{if(!o||typeof o!=='object'||Array.isArray(o)||Object.keys(o).sort().join(',')!==want.slice().sort().join(','))throw Error('Invalid object keys');};
async function post(path,request){
 mkdirSync(new URL(path+'/',root));save(path+'/request.json',request);const start=performance.now(),sent=new Date().toISOString();
 try{
 const response=await fetch('http://127.0.0.1:11435/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(request),signal:AbortSignal.timeout(120000)}),text=await response.text();writeFileSync(new URL(path+'/response.raw.json',root),text);const raw=JSON.parse(text);
 const complete=response.ok&&raw.done===true&&raw.done_reason==='stop'&&raw.prompt_eval_count>0&&raw.prompt_eval_count<32768&&raw.eval_count<512;save(path+'/completion.json',{complete,status:response.status,promptTokens:raw.prompt_eval_count,outputTokens:raw.eval_count});if(!complete)throw Error('Incomplete response');writeFileSync(new URL(path+'/content.raw.txt',root),raw.message.content);return JSON.parse(raw.message.content);
 }finally{save(path+'/timing.json',{sendUtc:sent,completeUtc:new Date().toISOString(),wallSeconds:(performance.now()-start)/1000});}
}
function validateAnalysis(a,d){
 keys(a,['mentionId','modifierEvents','mainClauseTimeQuotes']);if(a.mentionId!==d.selectionTargetId)throw Error('Analysis wrong target');
 const fragments=xs=>{if(!Array.isArray(xs)||xs.length>8||xs.some(s=>typeof s!=='string'||!s.length||!d.quote.includes(s)))throw Error('Invalid analysis quotation');};
 fragments(a.mainClauseTimeQuotes);if(!Array.isArray(a.modifierEvents)||a.modifierEvents.length>8)throw Error('Invalid event array');for(const e of a.modifierEvents){keys(e,['eventQuote','timeQuotes']);fragments([e.eventQuote]);fragments(e.timeQuotes);}
}
function select(a,d){keys(a,['mentionId','selectedQuote']);if(a.mentionId!==d.selectionTargetId||typeof a.selectedQuote!=='string'||!d.candidateQuotes.includes(a.selectedQuote))throw Error('Invalid selection');const at=d.quote.indexOf(a.selectedQuote);if(at<0||d.quote.indexOf(a.selectedQuote,at+1)!==-1)throw Error('Ambiguous quotation');const start=Array.from(d.quote.slice(0,at)).length;return {...a,start,end:start+Array.from(a.selectedQuote).length,rank:d.candidateQuotes.indexOf(a.selectedQuote)+1};}
for(const [key,q] of Object.entries(controls)){
 const caseId=key.split('-')[0],d=JSON.parse(q.messages[1].content),g=gold[caseId];
 for(const mode of ['control','two-stage']){
  const variant=caseId+'-'+mode;if(existsSync(new URL(variant+'/',root)))throw Error('No repeat attempts');mkdirSync(new URL(variant+'/',root));let selection=null,analysis=null,error=null,requestsSent=0;const start=performance.now(),sendUtc=new Date().toISOString();
  try{
   let request=q;
   if(mode==='two-stage'){
    requestsSent++;analysis=await post(variant+'/stage1',first[caseId]);validateAnalysis(analysis,d);save(variant+'/scope-analysis.json',analysis);request=structuredClone(second[caseId]);const data=JSON.parse(request.messages[1].content);data.scopeAnalysis=analysis;request.messages[1].content=JSON.stringify(data);
   }
   requestsSent++;selection=select(await post(variant+'/selection',request),d);
  }catch(e){error=String(e);}
  const pass=error===null&&selection?.selectedQuote===g.expectedQuote&&selection.start===g.expectedSpan[0]&&selection.end===g.expectedSpan[1];const row={variant,caseId,mode,selection,analysis,error,requestsSent,pass,sendUtc,completeUtc:new Date().toISOString(),wallSeconds:(performance.now()-start)/1000};rows.push(row);save(variant+'/evaluation.json',row);save('results.json',rows);console.log(JSON.stringify(row));
 }
}

/** Replay integrity and scoring without model calls. Recorded quality failures remain failures. */
import {readFile,readdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {parsePositionedSelection} from '../../../dist/positional-selection.js';
import {buildAdviceDailyEvidence} from '../../../dist/index.js';
const root=new URL('./',import.meta.url),read=async n=>JSON.parse(await readFile(new URL(n,root),'utf8'));
const check=(ok,message)=>{if(!ok)throw new Error(message);};
const frozen=await read('run-freeze.json'),summary=await read('summary.json');
for(const [name,digest] of Object.entries(frozen.hashes))check(createHash('sha256').update(await readFile(new URL(name,root))).digest('hex')===digest,'Changed fixed file: '+name);
const publicFreeze=await read('public-freeze.json');
for(const [name,digest] of Object.entries(publicFreeze.sha256))check(createHash('sha256').update(await readFile(new URL('../../../'+name,root))).digest('hex')===digest,'Changed public evaluation source: '+name);
check(Boolean(summary.finishedUTC),'Evaluation has not finished');
const names=await readdir(new URL('responses/',root)),requests=names.filter(n=>n.endsWith('.request.json')).sort();
check(requests.length===summary.requests&&requests.length<=60,'Wrong request count');
const payloads=[];
for(const name of requests){
 const prefix=name.slice(0,-'.request.json'.length),request=await read('responses/'+name);
 let response=null,error=null;
 if(names.includes(prefix+'.error.json'))error=await read('responses/'+prefix+'.error.json');
 if(names.includes(prefix+'.response.json')){
  try{response=await read('responses/'+prefix+'.response.json');}
  catch{check(error!==null,'Unparseable response without recorded error: '+prefix);}
 }
 check(response!==null||error!==null,'Missing response or recorded error: '+prefix);
 payloads.push({prefix,request,response,error});
}
const selectionRequests=await read('selection-requests.json');
check(summary.selection.length===8,'Selection stages missing');
for(let i=0;i<8;i++){
 const row=summary.selection[i],raw=payloads[i];check(row.id===selectionRequests[i].id,'Wrong selection order');
 check(JSON.stringify(raw.request)===JSON.stringify(selectionRequests[i].request),'Request differs from fixed plan');
 if(row.selection){
  check(raw.response?.done&&raw.response.done_reason==='stop','Incomplete response counted as selected');
  const selected=parsePositionedSelection(JSON.parse(raw.request.messages[1].content),raw.response.message.content);
  check(JSON.stringify(selected)===JSON.stringify(row.selection),'Selection replay mismatch');
 }else check(Boolean(row.error),'Unrecorded selection failure');
}
const dailyGold=await read('daily-expected.PRIVATE.json');check(summary.daily.length===16,'Daily stages missing');
for(const row of summary.daily){
 const raw=payloads.find(r=>r.prefix.endsWith('-daily-'+row.id+'-'+row.repetition)),gold=dailyGold.find(g=>g.id===row.id);
 check(Boolean(raw),'Missing daily request');let structure=false,pass=false;
 try{
  check(raw.response?.done&&raw.response.done_reason==='stop','Incomplete daily response');
  const actual=JSON.parse(raw.response.message.content);buildAdviceDailyEvidence({date:'2026-11-29',content:gold.content},actual);
  structure=true;pass=JSON.stringify(actual)===JSON.stringify(gold.expected);
 }catch{}
 check(structure===row.structure&&pass===row.pass,'Daily scoring mismatch: '+row.id);
}
check(summary.patterns.length===2&&summary.grounded!==null,'CLI integration stages missing');
let strictGroundedCoverage = false;
if(!summary.grounded.error){
 const output=await read('grounded-output.json'),spec=await read('grounded-spec.json');
 const ids=new Set();
 for(const item of output.evidence){
  const day=spec.dates.indexOf(item.date);
  check(day>=0&&spec.days[day].includes(item.quote)&&item.quote.trim()&&!ids.has(item.id),'Invalid grounded citation');
  ids.add(item.id);
 }
 for(const pattern of output.repeatedPatterns){
  check(pattern.evidenceDates.length>=2&&new Set(pattern.evidenceDates).size===pattern.evidenceDates.length,'Invalid pattern dates');
  check(pattern.evidenceIds.every(id=>ids.has(id)),'Unknown pattern citation');
 }
 const patterns=output.repeatedPatterns;
 const pass=patterns.length===1&&patterns[0].summary===spec.expectedPattern&&JSON.stringify(patterns[0].evidenceDates)===JSON.stringify(spec.dates)&&output.evidence.filter(e=>e.quote.includes('たい')).every(e=>e.kind==='wish');
 check(pass===summary.grounded.pass,'Grounded scoring mismatch');
 const criterion=await read('strict-grounded-criteria.json');
 check(criterion.beforeGroundedOutput===true&&Boolean(criterion.frozenUTC),'Missing stricter coverage criterion');
 strictGroundedCoverage=pass&&spec.dates.every((date,i)=>spec.days[i].split('\n').filter(Boolean).every(quote=>output.evidence.some(e=>e.date===date&&e.quote===quote&&e.kind===(quote.includes('たい')?'wish':'action'))));
}else check(!summary.grounded.pass,'Grounded error counted as pass');
const specs=await read('pattern-specs.json'),canonical=value=>JSON.stringify([...value].sort((a,b)=>a.summary.localeCompare(b.summary)));
for(const row of summary.patterns){
 if(row.error){check(!row.pass,'Error counted as pass');continue;}
 const output=await read('pattern-'+row.id+'-output.json'),spec=specs.find(s=>s.id===row.id);
 check(canonical(output.repeatedPatterns)===canonical(row.actual),'Pattern output mismatch');
 check((canonical(row.actual)===canonical(spec.expected))===row.pass,'Pattern scoring mismatch');
}
const known=await read('../ud-candidate-eval-2026-11-29/v10-heldout/expected.PRIVATE.json'),fresh=await read('public-expected.PRIVATE.json');
for(const row of summary.selection){const gold={...known,...fresh}[row.baseCaseId];const match=Boolean(row.selection&&row.selection.start===gold.start+row.offset&&row.selection.end===gold.end+row.offset);check(match===row.projectedMatch,'Projected scoring mismatch');}
const recheckFreeze=await read('daily-recheck/freeze.json');
for(const [name,digest] of Object.entries(recheckFreeze.hashes)){
 // Archive the evaluated source independently of later production changes.
 const archived=name.startsWith('../../../src/')?'daily-recheck/'+name.split('/').at(-1).replace('.ts','.snapshot.ts'):name;
 check(createHash('sha256').update(await readFile(new URL(archived,root))).digest('hex')===digest,'Changed recheck file: '+name);
}
const recheck=await read('daily-recheck/summary.json'),recheckCases=await read('daily-recheck/cases.json'),recheckRequests=await read('daily-recheck/requests.json');
check(recheck.finished&&recheck.results.length===42&&recheckCases.length===42&&recheckRequests.length===42,'Incomplete fixed recheck');
for(let i=0;i<42;i++){
 const row=recheck.results[i],gold=recheckCases[i];check(row.id===gold.id&&recheckRequests[i].id===gold.id,'Wrong recheck order');
 check(JSON.parse(recheckRequests[i].request.messages[1].content).content===gold.content,'Wrong recheck content');
 let structure=false,exact=false;
 try{const body=await read('daily-recheck/'+row.id+'.response.json');check(body.done&&body.done_reason==='stop','Incomplete response');const actual=JSON.parse(body.message.content);buildAdviceDailyEvidence({date:'2026-11-29',content:gold.content},actual);structure=true;exact=JSON.stringify(actual)===JSON.stringify(gold.expected);check(JSON.stringify(actual)===JSON.stringify(row.actual),'Wrong stored recheck output');}
 catch(error){if(row.structure)throw error;}
 check(structure===row.structure&&exact===row.exact,'Wrong recheck score: '+row.id);
}
console.log(JSON.stringify({integrity:'passed',modelRequests:summary.requests,selectionCompleted:summary.selection.filter(r=>r.selection).length,selectionProjectionMatches:summary.selection.filter(r=>r.projectedMatch).length,dailyMatches:summary.daily.filter(r=>r.pass).length,dailyTrials:16,grounded:summary.grounded.pass,strictGroundedCoverage,patterns:summary.patterns.map(r=>({id:r.id,pass:r.pass})),recheckTrials:42,recheckExact:recheck.results.filter(r=>r.exact).length,recheckRepeatedEight:recheck.results.slice(0,16).filter(r=>r.exact).length,note:'Integrity verification is not a quality pass; projection disagreements and other failures remain visible.'},null,2));

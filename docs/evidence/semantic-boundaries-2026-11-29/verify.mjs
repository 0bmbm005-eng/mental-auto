/** Offline integrity and scoring replay. Failures in model quality stay visible. */
import {readFile,readdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {buildAdviceDailyEvidence} from '../../../dist/index.js';
import {buildOllamaDailyExtractionRequest} from './historical-index.js';
import {restoreSelection} from '../../../dist/selection-context.js';
const root=new URL('./',import.meta.url),read=async n=>JSON.parse(await readFile(new URL(n,root),'utf8'));
const check=(ok,msg)=>{if(!ok)throw new Error(msg);},equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
for(const name of ['freeze.json','balanced/freeze.json','balanced-serial/freeze.json','selection-regression/freeze.json','integration/freeze.json','integration-patterns/freeze.json']){
 for(const [n,h] of Object.entries((await read(name)).hashes)){
  const archived=n==='../../../src/selection-context.ts'?'selection-context.snapshot.ts':n==='../../../src/index.ts'?'integration/index.snapshot.ts':n;
  check(createHash('sha256').update(await readFile(new URL(archived,root))).digest('hex')===h,'Changed fixed file: '+n);
 }
}
const first=await read('summary.json'),balanced=await read('balanced-serial/summary.json');
check(first.finished&&balanced.finished,'Incomplete comparison');
const cases=await read('daily-cases.json'),firstRequests=await read('daily-requests.json');
check(cases.length===42&&firstRequests.length===84&&first.daily.length===84,'Wrong first comparison size');
async function responseName(folder,index,row,width=3){
 const prefix=String(index+1).padStart(width,'0');
 const names=(await readdir(new URL(folder,root))).filter(n=>(width===2?n===prefix+'.request.json':n.startsWith(prefix+'-')&&n.endsWith('.request.json')));
 check(names.length===1,'Missing or duplicate actual request');
 const name=names[0],request=await read(folder+name);check(equal(request,row.request),'Request differs from frozen plan');
 return folder+name.replace('.request.json','.response.json');
}
async function dailyScore(folder,index,row,gold,saved){
 check(saved.id===row.id&&saved.arm===row.arm,'Wrong result order');
 const responseFile=await responseName(folder,index,row);
 let structure=false,exact=false;
 try{
  const body=await read(responseFile);check(body.done&&body.done_reason==='stop','Incomplete model response');
  const actual=JSON.parse(body.message.content);buildAdviceDailyEvidence({date:'2026-11-29',content:gold.content},actual);
  structure=true;exact=equal(actual,gold.expected);check(equal(actual,saved.actual),'Stored output mismatch');
 }catch(error){if(saved.structure)throw error;}
 check(structure===saved.structure&&exact===saved.exact,'Stored score mismatch: '+row.id+' '+row.arm);
}
for(let i=0;i<84;i++)await dailyScore('responses/',i,firstRequests[i],cases.find(c=>c.id===firstRequests[i].id),first.daily[i]);
const selectionRequests=await read('selection-requests.json');check(first.selection.length===3&&first.requests===87,'Wrong selection count');
for(let i=0;i<3;i++){
 const row=selectionRequests[i],saved=first.selection[i];check(row.id===saved.id,'Wrong selection order');
 const responseFile=await responseName('responses/',84+i,row);
 if(saved.error){check(!saved.selection,'Failed selection counted as success');continue;}
 const body=await read(responseFile);check(body.done&&body.done_reason==='stop','Incomplete selection');
 check(equal(restoreSelection(row.context,body.message.content),saved.selection),'Selection restoration mismatch');
}
check(equal(selectionRequests[0].request,selectionRequests[2].request),'Long and short model inputs differ');
const balancedCases=await read('balanced-serial/cases.json'),balancedRequests=await read('balanced-serial/requests.json');
check(balancedCases.development.length===42&&balancedCases.fresh.length===8&&balancedRequests.length===58&&balanced.results.length===58&&balanced.requests===58,'Wrong balanced comparison size');
const all=[...balancedCases.development,...balancedCases.fresh];
for(let i=0;i<58;i++)await dailyScore('balanced-serial/responses/',i,balancedRequests[i],all.find(c=>c.id===balancedRequests[i].id),balanced.results[i]);
for(const row of balancedRequests.filter(r=>r.arm==='variant')){
 const gold=all.find(c=>c.id===row.id);
 check(equal(buildOllamaDailyExtractionRequest({date:'2026-11-29',content:gold.content},row.request.model),row.request),'Adopted production prompt differs from evaluated variant');
}
const pair=(id,baseline,variant)=>({id,baseline:baseline.exact,variant:variant.exact,regressed:baseline.exact&&!variant.exact,improved:!baseline.exact&&variant.exact});
const firstPairs=cases.map(c=>pair(c.id,first.daily.find(r=>r.id===c.id&&r.arm==='baseline'),first.daily.find(r=>r.id===c.id&&r.arm==='variant')));
check(equal(firstPairs,first.pairs),'Wrong first paired scores');
const finalPairs=all.map(c=>pair(c.id,balancedCases.development.some(d=>d.id===c.id)?first.daily.find(r=>r.id===c.id&&r.arm==='baseline'):balanced.results.find(r=>r.id===c.id&&r.arm==='baseline'),balanced.results.find(r=>r.id===c.id&&r.arm==='variant')));
check(equal(finalPairs,balanced.pairs),'Wrong balanced paired scores');
const gate=pairs=>pairs.every(p=>!p.regressed)&&pairs.some(p=>p.id.includes('negative-inference')&&p.improved);
check(gate(firstPairs)===first.adoptDaily&&gate(finalPairs)===balanced.adoptDaily,'Wrong adoption decision');
const regression=await read('selection-regression/summary.json'),views=await read('selection-regression/previews.json'),expected=await read('selection-regression/expected.json');
check(regression.finished&&regression.planned===12&&regression.stoppedEarly&&regression.requests===regression.rows.length&&regression.rows.length<=12,'Invalid early-stop regression');
check(regression.rows.some(r=>r.status==='selected'&&!r.pass),'Early stop without a semantic regression');
for(let i=0;i<regression.rows.length;i++){
 const row=regression.rows[i],view=views[i],responseFile=await responseName('selection-regression/responses/',i,view,2);
 let pass=false;
 if(row.status==='selected'){
  const body=await read(responseFile);check(body.done&&body.done_reason==='stop','Incomplete regression response');
  const {focusSelection}=await import('../../../dist/selection-context.js');
  const selected=restoreSelection(focusSelection(view.bound),body.message.content);
  check(equal(selected,row.result.selection),'Wrong original position in regression');
  pass=selected.selectedQuote===expected[i].selectedQuote&&selected.start===expected[i].start&&selected.end===expected[i].end;
 }else check(row.status==='interrupted'&&Boolean(row.result.error),'Unrecorded regression interruption');
 check(row.pass===pass,'Wrong regression score');
}
check(regression.passed===regression.rows.filter(r=>r.pass).length&&regression.eligible===regression.rows.every(r=>r.pass),'Wrong regression adoption decision');
const interruptedRequests=await read('balanced/requests.json'),interruptedFiles=(await readdir(new URL('balanced/responses/',root))).filter(n=>n.endsWith('.request.json'));
for(let i=0;i<interruptedFiles.length;i++)await responseName('balanced/responses/',i,interruptedRequests[i]);
check(!(await read('balanced/summary.json')).finished,'Interrupted run unexpectedly finished');
const integration=await read('integration/summary.json'),patternIntegration=await read('integration-patterns/summary.json');
check(integration.finished&&integration.requests===3&&patternIntegration.finished,'Incomplete adopted-prompt integration');
const integrationSpec=await read('integration/specs.json'),grounded=await read('integration/grounded-output.json');
const coverage=integrationSpec.ground.dates.every((date,i)=>integrationSpec.ground.days[i].split('\n').filter(Boolean).every(quote=>grounded.evidence.some(e=>e.date===date&&e.quote===quote&&e.kind===(quote.includes('たい')?'wish':'action'))));
const groundPass=coverage&&grounded.repeatedPatterns.length===1&&grounded.repeatedPatterns[0].summary===integrationSpec.ground.expectedPattern&&equal(grounded.repeatedPatterns[0].evidenceDates,integrationSpec.ground.dates);
check(groundPass===integration.grounded.pass&&groundPass,'Adopted grounded integration failed');
check(integration.patterns.every(p=>!p.pass&&p.error.includes('Janome')),'Original interpreter errors were changed');
const patternSpecs=await read('integration-patterns/specs.json'),canonical=a=>JSON.stringify([...a].sort((x,y)=>x.summary.localeCompare(y.summary)));
check(patternIntegration.results.length===2,'Missing adopted pattern stages');
for(const row of patternIntegration.results){
 const spec=patternSpecs.find(s=>s.id===row.id),output=await read('integration-patterns/'+row.id+'-output.json');
 check((canonical(output.repeatedPatterns)===canonical(spec.expected))===row.pass&&row.pass,'Adopted pattern integration failed');
}
for(const [folder,count] of [['integration/',integration.requests],['integration-patterns/',patternIntegration.requests]]){
 const names=(await readdir(new URL(folder,root))).filter(n=>n.endsWith('.request.json'));check(names.length===count,'Wrong integration request count');
 for(const name of names){const body=await read(folder+name.replace('.request.json','.response.json'));check(body.done&&body.done_reason==='stop','Incomplete integration response');}
}
const short=first.selection[0].selection,long=first.selection[2].selection;
console.log(JSON.stringify({integrity:'passed',modelRequests:first.requests+balanced.requests+regression.requests+interruptedFiles.length+integration.requests+patternIntegration.requests,interruptedDailyRequests:interruptedFiles.length,first:{baseline:firstPairs.filter(p=>p.baseline).length,variant:firstPairs.filter(p=>p.variant).length,regressed:firstPairs.filter(p=>p.regressed).length,eligible:first.adoptDaily},balanced:{developmentBaseline:finalPairs.slice(0,42).filter(p=>p.baseline).length,developmentVariant:finalPairs.slice(0,42).filter(p=>p.variant).length,freshBaseline:finalPairs.slice(42).filter(p=>p.baseline).length,freshVariant:finalPairs.slice(42).filter(p=>p.variant).length,regressed:finalPairs.filter(p=>p.regressed).length,eligible:balanced.adoptDaily},selection:{completed:first.selection.filter(r=>r.selection).length,identicalShortLongRequests:true,sameSelectedQuote:Boolean(short&&long&&short.selectedQuote===long.selectedQuote),regressionCompleted:regression.completed,regressionPlanned:regression.planned,regressionPassed:regression.passed,eligible:regression.eligible},adoptedIntegration:{grounded:groundPass,patterns:patternIntegration.results.map(r=>({id:r.id,pass:r.pass}))},note:'Integrity is not a semantic quality guarantee. Independent annotation remains pending.'},null,2));

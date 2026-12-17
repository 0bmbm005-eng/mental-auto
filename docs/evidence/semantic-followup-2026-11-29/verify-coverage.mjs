import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {buildAdviceInput} from '../../../dist/index.js';
import {reviewCoverage,prepareCoverageReview} from './coverage-adopted.runtime.js';
import {buildCoverageConfirmation,parseCoverageConfirmation} from '../../../dist/coverage-confirmation.js';
import * as rejected from './coverage-rejected.runtime.js';
const root=new URL('.',import.meta.url),hash=b=>createHash('sha256').update(b).digest('hex'),eq=(a,b)=>assert.deepEqual(a,b);
const bytes=n=>readFile(new URL(n,root)),read=async n=>JSON.parse(await bytes(n));
const firstFreeze=await read('coverage-freeze.json');
eq(hash(await bytes('coverage-cases.json')),firstFreeze.cases);eq(hash(await bytes('coverage-rejected.snapshot.ts')),firstFreeze.source);
const first=(await read('coverage-cases.json')).cases;let rejectedFalse=0;
for(const c of first){const result=await read(c.id+'.result.json');let n=0;
 const post=async request=>{const call=result.calls[n++];assert(call);eq(request,call.request);return call.response;};
 const response=await post(c.item.request),initial=rejected.parseCoverageReview(c.item,response),confirmed=await rejected.confirmCoverageReview(c.item,initial,post);
 eq(n,result.calls.length);eq(response,result.response);eq(initial,result.initial);eq(confirmed,result.confirmed);
 const exact=confirmed.status==='reviewed'&&JSON.stringify(confirmed.omitted.map(u=>u.id).sort())===JSON.stringify([...c.expectedOmitted].sort())&&!confirmed.uncertain.length;
 eq(exact,result.exact);const falseCovered=confirmed.status==='reviewed'?confirmed.covered.filter(u=>c.expectedOmitted.includes(u.id)).map(u=>u.id):[];
 eq(falseCovered,result.falselyCovered);rejectedFalse+=falseCovered.length;
}
const freeze=await read('confirmation-freeze.json');eq(hash(await bytes('confirmation-cases.json')),freeze.cases);eq(hash(await bytes('../../../src/coverage-confirmation.ts')),freeze.source);
const unitCases=(await read('confirmation-cases.json')).cases,unitRows=[];
for(const c of unitCases){eq(buildCoverageConfirmation(c.item,c.unitId),c.request);eq((await read('confirmation-'+c.id+'.attempt.json')).request,c.request);
 const result=await read('confirmation-'+c.id+'.result.json');const parsed=parseCoverageConfirmation(c.item,c.unitId,result.response);eq(parsed,result.parsed);eq(result.exact,parsed.verdict===c.expected);
 unitRows.push({id:c.id,cohort:c.cohort,exact:result.exact});
}
const pipeline=[];
for(const c of first){
 const input=buildAdviceInput([{date:c.item.date,content:c.item.units.map(u=>u.quote).join('')}]);
 const output=JSON.stringify({schemaVersion:1,recordedStatements:c.item.claims.map(claim=>({date:c.item.date,statement:claim.text})),selfEvaluations:[],repeatedPatterns:[],ruminationNotice:'',nextAction:''});
 eq(prepareCoverageReview(input,output)[0],c.item);const initial=await read(c.id+'.result.json'),calls=[];
 const report=await reviewCoverage(input,output,true,async request=>{
  if(JSON.stringify(request)===JSON.stringify(c.item.request)){calls.push({origin:'saved-primary',request,response:initial.response});return initial.response;}
  const payload=JSON.parse(request.messages[1].content);const uc=unitCases.find(u=>u.id===c.id+'-'+payload.unitId);assert(uc);eq(request,uc.request);
  const result=await read('confirmation-'+uc.id+'.result.json');calls.push({origin:'saved-independent-confirmation',request,response:result.response});return result.response;
 });
 assert(report.status==='reviewed');eq(report.results.length,1);const result=report.results[0];assert(result.status==='reviewed');
 const exact=JSON.stringify(result.omitted.map(u=>u.id).sort())===JSON.stringify([...c.expectedOmitted].sort())&&!result.uncertain.length;
 const falseCovered=result.covered.filter(u=>c.expectedOmitted.includes(u.id)).map(u=>u.id);
 pipeline.push({id:c.id,exact,falseCovered,calls,report});
}
const sources={};for(const file of ['src/coverage-review.ts','src/coverage-confirmation.ts'])sources[file]=hash(await bytes(file==='src/coverage-review.ts'?'coverage-adopted.snapshot.ts':'../../../'+file));
const adoption={sources,unitRows,pipeline};
if(process.argv[2]==='--write'&&process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url)await writeFile(new URL('coverage-adoption.json',root),JSON.stringify(adoption,null,2)+'\n',{flag:'wx'});
else eq(adoption,await read('coverage-adoption.json'));
assert(unitRows.every(c=>c.exact));assert(pipeline.every(c=>c.exact&&!c.falseCovered.length));
console.log(JSON.stringify({integrity:'passed',rejectedFalseCovered:rejectedFalse,developmentUnits:unitRows.filter(c=>c.cohort==='development'&&c.exact).length,freshUnits:unitRows.filter(c=>c.cohort==='fresh'&&c.exact).length,pipelineMatched:pipeline.filter(c=>c.exact).length,pipelineTotal:pipeline.length,
 note:'19 live unit judgments, 12 offline integration replays using saved primary and independent confirmation responses. Author expectations; no universal completeness claim.'},null,2));

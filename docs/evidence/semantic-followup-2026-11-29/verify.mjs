/** Offline evidence replay. Retain failed and interrupted experiments as such. */
import './verify-coverage.mjs';
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {buildAdviceDailyEvidence,buildOllamaDailyExtractionRequest} from '../../../dist/index.js';
import {createOllamaDailyExtractionProvider} from './provider-adopted.runtime.js';
import {buildScopeReview,parseScopeReview} from '../../../dist/semantic-review.js';
import * as oldWish from './wish-rejected.runtime.js';
import * as newWish from './wish-adopted.runtime.js';
const root=new URL('.',import.meta.url),hash=b=>createHash('sha256').update(b).digest('hex'),eq=(a,b)=>assert.deepEqual(a,b);
const bytes=n=>readFile(new URL(n,root)),read=async n=>JSON.parse(await bytes(n));
const exists=async n=>{try{return await read(n)}catch(e){if(e.code==='ENOENT')return null;throw e;}};
const equalQuotes=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const firstFreeze=await read('daily/freeze.json');eq(hash(await bytes('daily/cases.json')),firstFreeze.cases);
const firstCases=(await read('daily/cases.json')).cases,firstStop=await read('daily/stopped.json');let firstCompleted=0;
for(const c of firstCases){const request=buildOllamaDailyExtractionRequest({date:'2026-11-29',content:c.content},'qwen3.5:9b');request.messages[0].content+=firstFreeze.addition;eq(request,c.request);
 const result=await exists('daily/'+c.id+'.result.json');if(!result)continue;firstCompleted++;eq((await read('daily/'+c.id+'.attempt.json')).request,c.request);
 if(result.response){const actual=JSON.parse(result.response);buildAdviceDailyEvidence({date:'2026-11-29',content:c.content},actual);eq(actual,result.actual);eq(result.exact,equalQuotes(actual,c.expected));}
 else {eq(c.id,firstStop.id);assert(result.error.includes('quote not found in source'));eq(result.exact,false);}
}
eq(firstCompleted,5);eq(firstStop.reason,'prior_pass_regressed');
const wishFreeze=await read('wish/freeze.json');eq(hash(await bytes('wish/cases.json')),wishFreeze.cases);eq(hash(await bytes('wish-rejected.snapshot.ts')),wishFreeze.source);
const wish=await read('wish/cases.json'),wishRows=[];let wishLive=0;
for(const c of wish.cases){eq(buildOllamaDailyExtractionRequest({date:'2026-11-29',content:c.content},'qwen3.5:9b'),c.baseRequest);
 const result=await read('wish/'+c.id+'.result.json');const first=result.calls[0];eq(first.request,c.baseRequest);eq(first.origin,c.baseResponse===undefined?'live':'saved-base');if(c.baseResponse!==undefined)eq(first.response,c.baseResponse);else wishLive++;
 const base=buildAdviceDailyEvidence({date:'2026-11-29',content:c.content},JSON.parse(first.response));eq(base,result.base);
 const items=oldWish.prepareWishScopeReviews(c.content,base,'qwen3.5:9b');if(c.reviews)eq(items,c.reviews);eq(result.calls.length,items.length+1);
 const reviews=[];for(const[i,item]of items.entries()){const call=result.calls[i+1];eq(call.request,item.request);eq(call.origin,'live');wishLive++;reviews.push({item,response:call.response,decision:oldWish.parseWishScopeReview(item,call.response)});}
 eq(reviews,result.reviews);const actual=oldWish.applyWishScopeReviews(base,reviews);eq(actual,result.actual);eq(result.exact,equalQuotes(actual,c.expected));wishRows.push({id:c.id,cohort:c.cohort,exact:result.exact,baseline:c.baseline});
}
let wishContrasts=0;for(const c of wish.contrasts){eq(oldWish.prepareWishScopeReviews(c.source,c.evidence,'qwen3.5:9b')[0],c.item);const result=await read('wish/contrast-'+c.id+'.result.json');eq((await read('wish/contrast-'+c.id+'.attempt.json')).request,c.item.request);eq(oldWish.parseWishScopeReview(c.item,result.response),result.decision);eq(result.exact,result.decision===c.expected);wishContrasts+=Number(result.exact);wishLive++;}
eq(wishContrasts,3);assert(!wishRows.some(c=>c.baseline&&!c.exact));
const scopeFreeze=await read('scope/freeze.json');eq(hash(await bytes('scope/cases.json')),scopeFreeze.cases);const scopeRows=[];
for(const c of(await read('scope/cases.json')).cases){const request=buildScopeReview(c.bound);request.messages[0].content+=scopeFreeze.addition;eq(request,c.request);eq((await read('scope/'+c.id+'.attempt.json')).request,c.request);
 const result=await read('scope/'+c.id+'.result.json');const parsed=parseScopeReview(c.bound,result.response);eq(parsed,result.parsed);const exact=parsed.disposition===c.expected&&equalQuotes(parsed.alternatives.map(a=>a.quote).sort(),[...c.expectedQuotes].sort());eq(exact,result.exact);scopeRows.push({id:c.id,cohort:c.cohort,exact});
}
const nextFreeze=await read('wish-v2/freeze.json');eq(hash(await bytes('wish-v2/cases.json')),nextFreeze.cases);eq(hash(await bytes('wish-adopted.snapshot.ts')),nextFreeze.source);
const next=await read('wish-v2/cases.json'),nextStop=await exists('wish-v2/stopped.json'),contrastRows=[],nextRows=[];
for(const c of next.contrasts){eq(newWish.prepareWishScopeReviews(c.source,c.evidence,'qwen3.5:9b')[0],c.item);const result=await exists('wish-v2/contrast-'+c.id+'.result.json');if(!result)continue;eq((await read('wish-v2/contrast-'+c.id+'.attempt.json')).request,c.item.request);
 if(result.response&&!result.error)eq(newWish.parseWishScopeReview(c.item,result.response),result.decision);eq(result.exact,result.decision===c.expected);contrastRows.push({id:c.id,cohort:c.cohort,exact:result.exact});
}
for(const c of next.cases){eq(buildOllamaDailyExtractionRequest({date:'2026-11-29',content:c.content},'qwen3.5:9b'),c.baseRequest);const result=await exists('wish-v2/'+c.id+'.result.json');if(!result)continue;
 const log={date:'2026-11-29',content:c.content},base=buildAdviceDailyEvidence(log,JSON.parse(c.baseResponse));eq(base,result.base);const items=newWish.prepareWishScopeReviews(c.content,base,'qwen3.5:9b');eq(items,c.reviews);eq(result.calls.length,items.length);
 const reviews=items.map((item,i)=>{const call=result.calls[i];eq(call.request,item.request);return{item,response:call.response,decision:newWish.parseWishScopeReview(item,call.response)};});eq(reviews,result.reviews);
 const actual=newWish.applyWishScopeReviews(base,reviews);eq(actual,result.actual);eq(result.exact,equalQuotes(actual,c.expected));nextRows.push({id:c.id,exact:result.exact,baseline:c.baseline});
}
if(nextStop){const row=[...contrastRows,...nextRows].find(c=>c.id===nextStop.id);assert(row&&!row.exact);}
else {eq(contrastRows.length,12);assert(contrastRows.every(c=>c.exact));eq(nextRows.length,64);assert(!nextRows.some(c=>c.baseline&&!c.exact));}
const eligible=!nextStop&&contrastRows.length===12&&contrastRows.every(c=>c.exact)&&nextRows.length===64&&nextRows.filter(c=>c.exact).length>=61&&!nextRows.some(c=>c.baseline&&!c.exact);
const result={globalPrompt:{completed:firstCompleted,planned:firstCases.length,adopted:false,missingRawResponseAtRejectedFailure:true},wishRejected:{liveCalls:wishLive,pipelineMatched:wishRows.filter(c=>c.exact).length,pipelineTotal:wishRows.length,contrastsMatched:wishContrasts,contrastsTotal:6},scope:{developmentMatched:scopeRows.filter(c=>c.cohort==='development'&&c.exact).length,freshMatched:scopeRows.filter(c=>c.cohort==='fresh'&&c.exact).length,adopted:false},wishV2:{contrastsCompleted:contrastRows.length,contrastsMatched:contrastRows.filter(c=>c.exact).length,pipelineCompleted:nextRows.length,baselineMatched:nextRows.filter(c=>c.baseline).length,pipelineMatched:nextRows.filter(c=>c.exact).length,regressed:nextRows.filter(c=>c.baseline&&!c.exact).length,eligible,stopped:nextStop}};
// An adopted provider must reproduce the saved requests, not only a helper.
const providerAdoption=await exists('wish-provider-adoption.json');
if(providerAdoption){assert(eligible);eq(hash(createOllamaDailyExtractionProvider.toString()),providerAdoption.providerFunction);eq(hash(await bytes('wish-adopted.snapshot.ts')),providerAdoption.scopeSource);eq(result.wishV2,providerAdoption.metrics);}
if(process.argv.includes('--provider')||providerAdoption){
 assert(!nextStop);for(const c of next.cases){const saved=await read('wish-v2/'+c.id+'.result.json');let n=0;
  const expected=[{request:c.baseRequest,response:c.baseResponse},...saved.calls];
  const fetchImpl=async(_url,options)=>{const call=expected[n++];assert(call);eq(JSON.parse(options.body),call.request);return new Response(JSON.stringify({done:true,done_reason:'stop',message:{content:call.response}}));};
  eq(await createOllamaDailyExtractionProvider('qwen3.5:9b',undefined,fetchImpl)({date:'2026-11-29',content:c.content}),buildAdviceDailyEvidence({date:'2026-11-29',content:c.content},saved.actual));eq(n,expected.length);
 }
 result.providerReplayed=64;
}
if(process.argv.includes('--write'))await writeFile(new URL('summary.json',root),JSON.stringify(result,null,2)+'\n',{flag:'wx'});
else eq(result,await read('summary.json'));
console.log(JSON.stringify({integrity:'passed',...result,note:'Integrity is not accuracy. Frozen author expectations, no new model calls; failed candidates remain failed.'},null,2));

import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {createOllamaDailyExtractionProvider as current,buildAdviceDailyEvidence,buildAdviceInput} from '../../../dist/index.js';
import {createOllamaDailyExtractionProvider as evaluated} from './provider-regression.runtime.js';
import {prepareWishScopeReviews,parseWishScopeReview} from '../../../dist/wish-scope-review.js';
import {reviewCoverage} from '../../../dist/coverage-review.js';
import {validateAnnotationReview} from '../../../dist/annotation-review.js';
const root=new URL('.',import.meta.url),bytes=n=>readFile(new URL(n,root)),read=async n=>JSON.parse(await bytes(n)),hash=x=>createHash('sha256').update(x).digest('hex');
const manifest=await read('adoption.json');
// Live source evolves after adoption; the 64 current-provider replays below verify it.
for(const[path,sha]of Object.entries(manifest.files)){
  if(path==='../../../src/index.ts')continue;
  assert.equal(hash(await bytes(path)),sha,path);
}
const regressionFreeze=await read('regression-freeze.json');assert.equal(hash(await bytes('regression-cases.json')),regressionFreeze.cases);assert.equal(hash(await bytes('wish-regression.snapshot.ts')),regressionFreeze.source);assert.equal(hash(evaluated.toString()),regressionFreeze.providerFunction);
const replay=async(provider,c,r)=>{let i=0;const actual=await provider('qwen3.5:9b',undefined,async(_url,options)=>{const saved=r.calls[i++];assert(saved,'Unexpected extra call');assert.deepEqual(JSON.parse(options.body),saved.request);return new Response(JSON.stringify({done:true,done_reason:'stop',message:{content:saved.response}}));})({date:'2026-11-29',content:c.content});assert.equal(i,r.calls.length);assert.deepEqual(actual,r.actual);assert.deepEqual(actual.map(({quote,kind})=>({quote,kind})),c.expected);};
const regression=await read('regression-cases.json');for(const c of regression.cases){const r=await read('regression-'+c.id+'.result.json');assert(r.exact);assert.deepEqual(r.calls[0].request,c.baseRequest);assert.equal(r.calls[0].response,c.baseResponse);await replay(evaluated,c,r);await replay(current,c,r);}
assert.equal(regression.cases.length,64);
assert.equal(hash(await bytes('fast-cases.json')),(await read('fast-freeze.json')).cases);let fast=0;const outgoing=[];
for(const c of(await read('fast-cases.json')).cases){const r=await read('fast-'+c.id+'.result.json');assert(r.exact);assert.equal(parseWishScopeReview(c.item,r.response),c.expected);const actual=prepareWishScopeReviews(c.source,c.evidence,'qwen3.5:9b')[0];assert.deepEqual(actual.request,c.request);outgoing.push(c.request);fast++;}assert.equal(fast,18);
assert.equal(hash(await bytes('pipeline-cases.json')),(await read('pipeline-freeze.json')).cases);let scopeExact=0;for(const c of(await read('pipeline-cases.json')).fresh){const r=await read('scope-'+c.id+'.result.json');assert.equal(r.exact,parseWishScopeReview(c.item,r.response)===c.expected);outgoing.push(c.item.request);if(r.exact)scopeExact++;else {assert.equal(c.id,'instruction-data');assert.throws(()=>prepareWishScopeReviews(c.source,c.evidence,'qwen3.5:9b'),/requires review/);}}assert.equal(scopeExact,5);
assert.equal(hash(await bytes('noncontent-cases.json')),(await read('noncontent-freeze.json')).cases);let noncontent=0;for(const c of(await read('noncontent-cases.json')).cases){const r=await read('noncontent-'+c.id+'.result.json');let n=0;const actual=await reviewCoverage(c.input,c.output,true,async request=>{const call=r.calls[n++];assert.deepEqual(request,call.request);outgoing.push(request);return call.response;});assert.deepEqual(actual,r.result);assert.equal(n,r.calls.length);assert(r.exact);assert(actual.results[0].omitted.length);noncontent++;}assert.equal(noncontent,3);
for(const c of regression.cases)for(const call of(await read('regression-'+c.id+'.result.json')).calls)outgoing.push(call.request);
const humanText=(await bytes('human-inputs.json')).toString(),human=JSON.parse(humanText);assert.equal(human.cases.length,16);for(const c of human.cases){assert(!JSON.stringify(outgoing).includes(c.source));assert(!Object.hasOwn(c,'expected'));}const form=(await bytes('human-review.html')).toString(),payload=JSON.parse(form.match(/<script id="packet" type="application\/json">([\s\S]*?)<\/script>/)[1]);assert.deepEqual(payload.cases,human.cases);assert.equal(payload.sourceSha256,hash(humanText));const unfinished={schemaVersion:1,sourceSha256:hash(humanText),annotator:{id:'verification-only',kind:'human',method:'blind-review',independenceDeclared:false},items:human.cases.map(c=>({caseId:c.caseId,decision:'unresolved',spans:[],note:'未取得'}))};assert.equal(validateAnnotationReview(humanText,unfinished).unresolved,16);
console.log(JSON.stringify({regressionReplay:64,currentProviderReplay:64,fastContrasts:18,expandedScope:scopeExact,expandedScopeFailed:1,controlledNonContentChecks:noncontent,blindSupplementUnsent:16,independentAnnotationsReceived:0,unknownInputGuarantee:false},null,2));

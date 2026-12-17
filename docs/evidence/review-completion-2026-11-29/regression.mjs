import{readFile,writeFile}from'node:fs/promises';
import{createHash}from'node:crypto';
import assert from'node:assert/strict';
import{createOllamaDailyExtractionProvider}from'./provider-regression.runtime.js';
import{postReview}from'../../../dist/semantic-review.js';
const root=new URL('.',import.meta.url),read=async n=>JSON.parse(await readFile(new URL(n,root))),hash=x=>createHash('sha256').update(x).digest('hex'),save=(n,v)=>writeFile(new URL(n,root),JSON.stringify(v,null,2)+'\n',{flag:'wx'});
if(process.argv[2]==='--prepare'){
 const{cases}=await read('pipeline-cases.json');await save('regression-cases.json',{annotation:'Same 64 frozen author expectations; no expected labels changed after observations.',cases});await save('regression-freeze.json',{cases:hash(await readFile(new URL('regression-cases.json',root))),source:hash(await readFile(new URL('wish-regression.snapshot.ts',root))),providerFunction:hash(createOllamaDailyExtractionProvider.toString())});console.log('Frozen current regression');
}else{
 const bytes=await readFile(new URL('regression-cases.json',root)),freeze=await read('regression-freeze.json');assert.equal(hash(bytes),freeze.cases);assert.equal(hash(await readFile(new URL('wish-regression.snapshot.ts',root))),freeze.source);assert.equal(hash(createOllamaDailyExtractionProvider.toString()),freeze.providerFunction);
 const cache=new Map();for(const c of(await read('fast-cases.json')).cases){const r=await read('fast-'+c.id+'.result.json');cache.set(JSON.stringify(c.request),r.response);}
 for(const c of(await read('pipeline-cases.json')).fresh){const r=await read('scope-'+c.id+'.result.json');cache.set(JSON.stringify(c.item.request),r.response);}
 for(const c of JSON.parse(bytes).cases){await save('regression-'+c.id+'.attempt.json',{startedUTC:new Date().toISOString()});const calls=[];let result;try{
 const actual=await createOllamaDailyExtractionProvider('qwen3.5:9b',undefined,async(_url,options)=>{const request=JSON.parse(options.body),entry={request};calls.push(entry);if(!request.format.properties?.reviewId){assert.deepEqual(request,c.baseRequest);entry.origin='saved-base';entry.response=c.baseResponse;}else if(cache.has(JSON.stringify(request))){entry.origin='saved-confirmation';entry.response=cache.get(JSON.stringify(request));}else{entry.origin='live';entry.response=await postReview(request);cache.set(JSON.stringify(request),entry.response);}return new Response(JSON.stringify({done:true,done_reason:'stop',message:{content:entry.response}}));})({date:'2026-11-29',content:c.content});result={actual,calls,exact:JSON.stringify(actual.map(({quote,kind})=>({quote,kind})))===JSON.stringify(c.expected)};
 }catch(e){result={error:String(e),calls,exact:false};}await save('regression-'+c.id+'.result.json',result);console.log(c.id,result.exact);if(!result.exact){await save('regression-stopped.json',{id:c.id});break;}}
}

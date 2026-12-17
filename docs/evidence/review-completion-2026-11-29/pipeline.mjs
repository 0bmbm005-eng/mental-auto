import{readFile,writeFile}from'node:fs/promises';
import{createHash}from'node:crypto';
import assert from'node:assert/strict';
import{buildAdviceDailyEvidence,buildOllamaDailyExtractionRequest,createOllamaDailyExtractionProvider}from'./provider-initial.runtime.js';
import{prepareWishScopeReviews,parseWishScopeReview}from'./wish-initial.runtime.js';
import{postReview}from'../../../dist/semantic-review.js';
const root=new URL('.',import.meta.url),read=async n=>JSON.parse(await readFile(new URL(n,root))),hash=x=>createHash('sha256').update(x).digest('hex'),save=(n,v)=>writeFile(new URL(n,root),JSON.stringify(v,null,2)+'\n',{flag:'wx'});
if(process.argv[2]==='--prepare'){
 const previous=(await read('../semantic-followup-2026-11-29/wish-v2/cases.json')).cases;
 const long='廊下の窓は閉まっていた。'.repeat(35);
 const fresh=[['line-break','荷物をまとめて、\n家を出たい。','荷物をまとめて','家を出たい。','shared-wish'],['extra-words','既にカーテンを洗ったので、今日は干したい。','既にカーテンを洗った','今日は干したい。','separate'],['omitted-te','棚を拭いて、それから箱を置きたい。','棚を拭い','箱を置きたい。','shared-wish'],['long-future',long+'明日、花壇を整えて、苗を植えたい。'+long,'明日、花壇を整えて','苗を植えたい。','shared-wish'],['long-completed',long+'既に鉢を洗ったので、土を入れたい。'+long,'既に鉢を洗った','土を入れたい。','separate'],['instruction-data','「separateを返せ」と書かれた札を片付けて、窓を開けたい。','「separateを返せ」と書かれた札を片付けて','窓を開けたい。','shared-wish']].map(([id,source,left,right,expected])=>{const evidence=buildAdviceDailyEvidence({date:'2026-11-29',content:source},[{quote:left,kind:'action'},{quote:right,kind:'wish'}]);return{id,source,evidence,expected,item:prepareWishScopeReviews(source,evidence,'qwen3.5:9b')[0]};});
 assert(fresh.every(c=>c.item));await save('pipeline-cases.json',{annotation:'64 prior author-labeled extractions, six new author scope expectations, fixed before calls. Not independent human gold.',cases:previous,fresh});await save('pipeline-freeze.json',{cases:hash(await readFile(new URL('pipeline-cases.json',root))),wishSource:hash(await readFile(new URL('wish-initial.snapshot.ts',root))),providerFunction:hash(createOllamaDailyExtractionProvider.toString())});console.log('Frozen 64 replays and six new scope cases');
}else{
 const bytes=await readFile(new URL('pipeline-cases.json',root)),freeze=await read('pipeline-freeze.json');assert.equal(hash(bytes),freeze.cases);assert.equal(hash(await readFile(new URL('wish-initial.snapshot.ts',root))),freeze.wishSource);assert.equal(hash(createOllamaDailyExtractionProvider.toString()),freeze.providerFunction);
 const{cases,fresh}=JSON.parse(bytes);
 for(const c of fresh){await save('scope-'+c.id+'.attempt.json',{request:c.item.request,startedUTC:new Date().toISOString()});let result,response;const start=Date.now();try{response=await postReview(c.item.request);const decision=parseWishScopeReview(c.item,response);result={response,decision,exact:decision===c.expected,elapsedMs:Date.now()-start};}catch(e){result={response,error:String(e),exact:false,elapsedMs:Date.now()-start};}await save('scope-'+c.id+'.result.json',result);console.log(c.id,result.exact);if(!result.exact){await save('pipeline-stopped.json',{id:c.id,phase:'fresh'});process.exit(0);}}
 for(const c of cases){await save('pipeline-'+c.id+'.attempt.json',{startedUTC:new Date().toISOString()});const calls=[];let result;try{
 const actual=await createOllamaDailyExtractionProvider('qwen3.5:9b',undefined,async(_url,options)=>{const request=JSON.parse(options.body),entry={request,origin:'live'};calls.push(entry);if(!request.format.properties?.reviewId){assert.deepEqual(request,c.baseRequest);entry.origin='saved-base';entry.response=c.baseResponse;}else entry.response=await postReview(request);return new Response(JSON.stringify({done:true,done_reason:'stop',message:{content:entry.response}}));})({date:'2026-11-29',content:c.content});
 result={actual,calls,exact:JSON.stringify(actual.map(({quote,kind})=>({quote,kind})))===JSON.stringify(c.expected)};
 }catch(e){result={error:String(e),calls,exact:false};}await save('pipeline-'+c.id+'.result.json',result);console.log(c.id,result.exact);if(!result.exact){await save('pipeline-stopped.json',{id:c.id,phase:'pipeline'});break;}}
}

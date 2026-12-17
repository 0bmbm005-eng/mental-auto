import{readFile,writeFile,mkdir}from'node:fs/promises';
import{createHash}from'node:crypto';
import{buildOllamaDailyExtractionRequest,buildAdviceDailyEvidence}from'../../../dist/index.js';
import{prepareWishScopeReviews,parseWishScopeReview,applyWishScopeReviews}from'./wish-rejected.runtime.js';
import{postReview}from'../../../dist/semantic-review.js';
const root=new URL('wish/',import.meta.url),hash=b=>createHash('sha256').update(b).digest('hex');
const save=(n,v)=>writeFile(new URL(n,root),JSON.stringify(v,null,2)+'\n',{flag:'wx'}),read=async n=>JSON.parse(await readFile(new URL(n,root)));
if(process.argv[2]==='--prepare'){
 await mkdir(root,{recursive:true});const old=(await read('../../all-remaining-2026-11-29/daily/cases.json')).cases,cases=[];
 for(const c of old){const result=await read('../../all-remaining-2026-11-29/daily/'+c.id+'.result.json');const base=buildAdviceDailyEvidence({date:'2026-11-29',content:c.content},JSON.parse(result.response));cases.push({id:c.id,cohort:'development',content:c.content,expected:c.expected,baseline:result.exact,baseRequest:c.request,baseResponse:result.response,reviews:prepareWishScopeReviews(c.content,base,'qwen3.5:9b')});}
 for(const c of(await read('../daily/cases.json')).cases.filter(c=>c.cohort==='fresh'))cases.push({id:c.id,cohort:'fresh',content:c.content,expected:c.expected,baseRequest:buildOllamaDailyExtractionRequest({date:'2026-11-29',content:c.content},'qwen3.5:9b')});
 const contrasts=[
 ['shared-simple','道具を並べて、作業を始めたい。','道具を並べて','作業を始めたい。','shared-wish'],
 ['completed-explicit','既に道具を並べ終えて、作業を始めたい。','既に道具を並べ終えて','作業を始めたい。','separate'],
 ['future-completion','これから道具を並べ終えてから、作業を始めたい。','これから道具を並べ終えてから','作業を始めたい。','shared-wish'],
 ['completed-reason','道具を並べ終えたので、作業を始めたい。','道具を並べ終えたので','作業を始めたい。','separate'],
 ['completed-already','すでに布を切って、次は縫いたい。','すでに布を切って','次は縫いたい。','separate'],
 ['shared-new','窓を磨いて、景色を眺めたい。','窓を磨いて','景色を眺めたい。','shared-wish'],
 ].map(([id,source,left,right,expected])=>{const evidence=buildAdviceDailyEvidence({date:'2026-11-29',content:source},[{quote:left,kind:'action'},{quote:right,kind:'wish'}]);return{id,source,evidence,expected,item:prepareWishScopeReviews(source,evidence,'qwen3.5:9b')[0]};});
 await save('cases.json',{annotation:'56 saved baseline extractions, eight new live extractions and six dedicated scope contrasts. Author expectations frozen before calls.',cases,contrasts});await save('freeze.json',{cases:hash(await readFile(new URL('cases.json',root))),source:hash(await readFile(new URL('../wish-rejected.snapshot.ts',root)))});console.log('Frozen 64 pipeline cases and six review contrasts');
}else{
 const bytes=await readFile(new URL('cases.json',root)),freeze=await read('freeze.json');if(hash(bytes)!==freeze.cases||hash(await readFile(new URL('../wish-rejected.snapshot.ts',root)))!==freeze.source)throw Error('Changed frozen experiment');
 const {cases,contrasts}=JSON.parse(bytes);
 for(const c of cases){const calls=[];const post=async request=>{const call={origin:'live',request};calls.push(call);try{return call.response=await postReview(request)}catch(e){call.error=String(e);throw e}};await save(c.id+'.attempt.json',{startedUTC:new Date().toISOString()});let result;
 try{let response=c.baseResponse;if(response===undefined)response=await post(c.baseRequest);else calls.push({origin:'saved-base',request:c.baseRequest,response});const log={date:'2026-11-29',content:c.content},base=buildAdviceDailyEvidence(log,JSON.parse(response)),items=prepareWishScopeReviews(c.content,base,'qwen3.5:9b'),reviews=[];
 for(const item of items){const response=await post(item.request);reviews.push({item,response,decision:parseWishScopeReview(item,response)});}
 const actual=applyWishScopeReviews(base,reviews);buildAdviceDailyEvidence(log,actual);result={calls,base,reviews,actual,exact:JSON.stringify(actual)===JSON.stringify(c.expected)};
 }catch(e){result={calls,error:String(e),exact:false};}
 await save(c.id+'.result.json',result);console.log(c.id,result.exact);
 if(c.baseline&&!result.exact){await save('stopped.json',{id:c.id,reason:'prior_pass_regressed'});console.log('STOP regression');process.exit(0);}
 }
 for(const c of contrasts){await save('contrast-'+c.id+'.attempt.json',{startedUTC:new Date().toISOString(),request:c.item.request});let result;try{const response=await postReview(c.item.request),decision=parseWishScopeReview(c.item,response);result={response,decision,exact:decision===c.expected};}catch(e){result={error:String(e),exact:false};}await save('contrast-'+c.id+'.result.json',result);console.log('contrast '+c.id,result.exact);}
}

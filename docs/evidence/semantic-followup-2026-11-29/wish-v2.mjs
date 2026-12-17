import{readFile,writeFile,mkdir}from'node:fs/promises';
import{createHash}from'node:crypto';
import{buildAdviceDailyEvidence}from'../../../dist/index.js';
import{prepareWishScopeReviews,parseWishScopeReview,applyWishScopeReviews}from'../../../dist/wish-scope-review.js';
import{postReview}from'../../../dist/semantic-review.js';
const root=new URL('wish-v2/',import.meta.url),hash=b=>createHash('sha256').update(b).digest('hex');
const save=(n,v)=>writeFile(new URL(n,root),JSON.stringify(v,null,2)+'\n',{flag:'wx'}),read=async n=>JSON.parse(await readFile(new URL(n,root)));
if(process.argv[2]==='--prepare'){
 await mkdir(root,{recursive:true});const prior=await read('../wish/cases.json'),cases=[];
 for(const c of prior.cases){const result=await read('../wish/'+c.id+'.result.json');const base=result.base;const items=base.map(({quote,kind})=>({quote,kind}));cases.push({id:c.id,content:c.content,expected:c.expected,baseRequest:c.baseRequest,baseResponse:result.calls[0].response,baseline:JSON.stringify(items)===JSON.stringify(c.expected),reviews:prepareWishScopeReviews(c.content,base,'qwen3.5:9b')});}
 const contrasts=prior.contrasts.map(c=>({...c,cohort:'development',item:prepareWishScopeReviews(c.source,c.evidence,'qwen3.5:9b')[0]}));
 const fresh=[
 ['chair-completed','先ほど椅子を運び終えて、次は机を動かしたい。','先ほど椅子を運び終えて','次は机を動かしたい。','separate'],
 ['chair-future','これから椅子を運んで、机も動かしたい。','これから椅子を運んで','机も動かしたい。','shared-wish'],
 ['dish-already','皿はもう洗って、今は鍋を洗いたい。','皿はもう洗って','今は鍋を洗いたい。','separate'],
 ['dish-future','皿を洗ってから、鍋も洗いたい。','皿を洗ってから','鍋も洗いたい。','shared-wish'],
 ['fabric-completed','布は既に裁断したので、これから縫いたい。','布は既に裁断したので','これから縫いたい。','separate'],
 ['fabric-future','明日布を裁断して、服を縫いたい。','明日布を裁断して','服を縫いたい。','shared-wish'],
 ];
 for(const[id,source,left,right,expected]of fresh){const evidence=buildAdviceDailyEvidence({date:'2026-11-29',content:source},[{quote:left,kind:'action'},{quote:right,kind:'wish'}]);contrasts.push({id,source,evidence,expected,cohort:'fresh',item:prepareWishScopeReviews(source,evidence,'qwen3.5:9b')[0]});}
 await save('cases.json',{annotation:'64 saved base extractions; six prior and six fresh author scope contrasts fixed before responses. Thinking and balanced examples are a combined variant, not a factorial attribution.',cases,contrasts});await save('freeze.json',{cases:hash(await readFile(new URL('cases.json',root))),source:hash(await readFile(new URL('../../../src/wish-scope-review.ts',import.meta.url)))});console.log('Frozen 64 base cases and 12 contrasts');
}else{
 const bytes=await readFile(new URL('cases.json',root)),freeze=await read('freeze.json');if(hash(bytes)!==freeze.cases||hash(await readFile(new URL('../../../src/wish-scope-review.ts',import.meta.url)))!==freeze.source)throw Error('Changed experiment');
 const{cases,contrasts}=JSON.parse(bytes);
 for(const c of contrasts){await save('contrast-'+c.id+'.attempt.json',{startedUTC:new Date().toISOString(),request:c.item.request});let result,response;try{response=await postReview(c.item.request);const decision=parseWishScopeReview(c.item,response);result={response,decision,exact:decision===c.expected};}catch(e){result={...(response===undefined?{}:{response}),error:String(e),exact:false};}await save('contrast-'+c.id+'.result.json',result);console.log(c.cohort+' contrast '+c.id,result.exact);if(!result.exact){await save('stopped.json',{id:c.id,reason:'scope_contrast_failed'});process.exit(0);}}
 for(const c of cases){await save(c.id+'.attempt.json',{startedUTC:new Date().toISOString()});const calls=[];let result;try{const log={date:'2026-11-29',content:c.content},base=buildAdviceDailyEvidence(log,JSON.parse(c.baseResponse)),items=prepareWishScopeReviews(c.content,base,'qwen3.5:9b'),reviews=[];
  for(const item of items){const call={request:item.request};calls.push(call);call.response=await postReview(item.request);reviews.push({item,response:call.response,decision:parseWishScopeReview(item,call.response)});}
  const actual=applyWishScopeReviews(base,reviews);buildAdviceDailyEvidence(log,actual);result={base,reviews,calls,actual,exact:JSON.stringify(actual)===JSON.stringify(c.expected)};
 }catch(e){result={calls,error:String(e),exact:false};}await save(c.id+'.result.json',result);console.log(c.id,result.exact);if(c.baseline&&!result.exact){await save('stopped.json',{id:c.id,reason:'prior_pass_regressed'});process.exit(0);}}
}

import{readFile,writeFile}from'node:fs/promises';
import{createHash}from'node:crypto';
import{buildAdviceDailyEvidence}from'../../../dist/index.js';
import{prepareWishScopeReviews,parseWishScopeReview}from'../semantic-followup-2026-11-29/wish-adopted.runtime.js';
import{postReview}from'../../../dist/semantic-review.js';
const root=new URL('.',import.meta.url),hash=x=>createHash('sha256').update(x).digest('hex'),read=async n=>JSON.parse(await readFile(new URL(n,root))),save=(n,v)=>writeFile(new URL(n,root),JSON.stringify(v,null,2)+'\n',{flag:'wx'});
if(process.argv[2]==='--prepare'){
 const old=(await read('../semantic-followup-2026-11-29/wish-v2/cases.json')).contrasts;
 const cases=old.map(c=>({...c,cohort:'development'}));
 const fresh=[['not-yet','まだ道具を運んで、台を組み立てたい。','まだ道具を運んで','台を組み立てたい。','shared-wish'],['earlier','先ほど紙を裁って、今は糊を塗りたい。','先ほど紙を裁って','今は糊を塗りたい。','separate'],['water-done','もう水をくんで、次は草花にやりたい。','もう水をくんで','次は草花にやりたい。','separate'],['tomorrow','明日は、畑を耕して、種をまきたい。','明日は、畑を耕して','種をまきたい。','shared-wish'],['future-finish','糊を塗り終えてから、箱を閉じたい。','糊を塗り終えてから','箱を閉じたい。','shared-wish'],['past-finish','水はくみ終えたので、草花にやりたい。','水はくみ終えたので','草花にやりたい。','separate']];
 for(const[id,source,left,right,expected]of fresh){const evidence=buildAdviceDailyEvidence({date:'2026-11-29',content:source},[{quote:left,kind:'action'},{quote:right,kind:'wish'}]);cases.push({id,cohort:'fresh',source,evidence,expected,item:prepareWishScopeReviews(source,evidence,'qwen3.5:9b')[0]});}
 for(const c of cases){c.request=structuredClone(c.item.request);c.request.think=false;c.request.options.num_predict=512;}
 await save('fast-cases.json',{annotation:'12 development and six fresh author expectations fixed before calls; balanced prompt held constant, thinking off and output limit 512.',cases});await save('fast-freeze.json',{cases:hash(await readFile(new URL('fast-cases.json',root)))});console.log('Frozen 18 fast cases');
}else{
 const bytes=await readFile(new URL('fast-cases.json',root));if(hash(bytes)!==(await read('fast-freeze.json')).cases)throw Error('Changed cases');
 for(const c of JSON.parse(bytes).cases){await save('fast-'+c.id+'.attempt.json',{request:c.request,startedUTC:new Date().toISOString()});let result,response;const started=Date.now();try{response=await postReview(c.request);const decision=parseWishScopeReview(c.item,response);result={response,decision,exact:decision===c.expected,elapsedMs:Date.now()-started};}catch(e){result={response,error:String(e),exact:false,elapsedMs:Date.now()-started};}await save('fast-'+c.id+'.result.json',result);console.log(c.id,result.exact,result.elapsedMs);if(!result.exact){await save('fast-stopped.json',{id:c.id,reason:'contrast_failed'});break;}}
}

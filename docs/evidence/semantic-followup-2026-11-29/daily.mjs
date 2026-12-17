import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {buildOllamaDailyExtractionRequest,buildAdviceDailyEvidence} from '../../../dist/index.js';
import {postReview} from '../../../dist/semantic-review.js';
const root=new URL('daily/',import.meta.url),hash=b=>createHash('sha256').update(b).digest('hex');
const save=(n,v)=>writeFile(new URL(n,root),JSON.stringify(v,null,2)+'\n',{flag:'wx'});
if(process.argv[2]==='--prepare'){
 await mkdir(root,{recursive:true});
 const old=JSON.parse(await readFile(new URL('../../all-remaining-2026-11-29/daily/cases.json',root))).cases;
 const cases=[];
 for(const c of old){const baseline=JSON.parse(await readFile(new URL('../../all-remaining-2026-11-29/daily/'+c.id+'.result.json',root))).exact;cases.push({id:c.id,content:c.content,expected:c.expected,cohort:'development',baseline});}
 const fresh=[
 ['shared-clothes','服を畳んで、棚にしまいたい。',[{quote:'服を畳んで、棚にしまいたい。',kind:'wish'}]],
 ['shared-cooking','鍋を洗って、料理を始めたい。',[{quote:'鍋を洗って、料理を始めたい。',kind:'wish'}]],
 ['completed-clothes','服を畳んだ。棚にしまいたい。',[{quote:'服を畳んだ。',kind:'action'},{quote:'棚にしまいたい。',kind:'wish'}]],
 ['completed-cooking','鍋は洗い終えた。料理を始めたい。',[{quote:'鍋は洗い終えた。',kind:'action'},{quote:'料理を始めたい。',kind:'wish'}]],
 ['mixed-thread','布を切ったが、糸は見つからなかった。',[{quote:'布を切った',kind:'action'},{quote:'糸は見つからなかった。',kind:'observation'}]],
 ['perception-bell','夕方、鐘の音を聞いた。',[{quote:'夕方、鐘の音を聞いた。',kind:'observation'}]],
 ['negative-lost','鍵をなくしたとは思わない。',[{quote:'鍵をなくしたとは思わない。',kind:'inference'}]],
 ['self-short-temper','私は気が短いと思う。',[{quote:'私は気が短いと思う。',kind:'selfEvaluation'}]],
 ];
 for(const[id,content,expected]of fresh)cases.push({id,content,expected,cohort:'fresh'});
 const addition='\n希望が末尾にある「Aて、Bたい」では、Aの完了が原文で独立に明示されない限り、Aもこれから望む手順として引用全体をwishにします。例：入力「紙を切って、封筒を作りたい。」→[{"quote":"紙を切って、封筒を作りたい。","kind":"wish"}]。対照：入力「紙を切り終えた。封筒を作りたい。」→[{"quote":"紙を切り終えた。","kind":"action"},{"quote":"封筒を作りたい。","kind":"wish"}]。希望の前に動詞があるだけでは完了した事実を補わないでください。';
 for(const c of cases){c.request=buildOllamaDailyExtractionRequest({date:'2026-11-29',content:c.content},'qwen3.5:9b');c.request.messages[0].content+=addition;}
 await save('cases.json',{annotation:'56 prior development and eight new author-annotated contrasts, frozen before responses; not independent gold.',cases});
 await save('freeze.json',{cases:hash(await readFile(new URL('cases.json',root))),addition});console.log('Frozen 64 daily cases');
}else{
 const bytes=await readFile(new URL('cases.json',root)),freeze=JSON.parse(await readFile(new URL('freeze.json',root)));if(hash(bytes)!==freeze.cases)throw Error('Changed cases');
 for(const c of JSON.parse(bytes).cases){await save(c.id+'.attempt.json',{request:c.request,startedUTC:new Date().toISOString()});let result,response;
 try{response=await postReview(c.request);const actual=JSON.parse(response);buildAdviceDailyEvidence({date:'2026-11-29',content:c.content},actual);result={response,actual,exact:JSON.stringify(actual)===JSON.stringify(c.expected)};}catch(e){result={...(response===undefined?{}:{response}),error:String(e),exact:false};}
 await save(c.id+'.result.json',result);console.log(c.id,result.exact);
 if(c.baseline&&!result.exact){await save('stopped.json',{id:c.id,reason:'prior_pass_regressed'});console.log('STOP: prior pass regressed');break;}
 }
}

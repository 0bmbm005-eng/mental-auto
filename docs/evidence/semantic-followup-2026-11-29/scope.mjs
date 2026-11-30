import{readFile,writeFile,mkdir}from'node:fs/promises';
import{createHash}from'node:crypto';
import{bindPositionedSelection}from'../../../dist/positional-selection.js';
import{buildScopeReview,parseScopeReview,postReview}from'../../../dist/semantic-review.js';
const root=new URL('scope/',import.meta.url),hash=b=>createHash('sha256').update(b).digest('hex');
const read=async n=>JSON.parse(await readFile(new URL(n,root))),save=(n,v)=>writeFile(new URL(n,root),JSON.stringify(v,null,2)+'\n',{flag:'wx'});
if(process.argv[2]==='--prepare'){
 await mkdir(root,{recursive:true});const old=(await read('../../all-remaining-2026-11-29/scope-coverage/cases.json')).cases.filter(c=>c.kind==='scope');
 const cases=old.map(c=>({id:c.id,cohort:'development',bound:c.bound,expected:c.expected,expectedQuotes:c.expectedQuotes}));
 const fresh=[
 ['workshop-explicit','工房で削った木片を、自宅で磨いた。','木片',['工房で削った','削った'],'clear',['工房で削った']],
 ['nightly-explicit','毎晩使う湯飲みを、今朝初めて洗った。','湯飲み',['毎晩使う','使う'],'clear',['毎晩使う']],
 ['garden-kitchen-explicit','庭で、昨夜台所で焼いたパンを昼に食べた。','パン',['庭で、昨夜台所で焼いた','昨夜台所で焼いた','台所で焼いた','焼いた'],'clear',['昨夜台所で焼いた']],
 ['monthly-yearly-explicit','毎月、年に一度だけ使う道具を点検した。','道具',['毎月、年に一度だけ使う','年に一度だけ使う','使う'],'clear',['年に一度だけ使う']],
 ['port-ambiguous','港で撮った写真を飾った。','写真',['港で撮った','撮った'],'ambiguous',['港で撮った','撮った']],
 ['magazine-ambiguous','毎晩読む雑誌をしまった。','雑誌',['毎晩読む','読む'],'ambiguous',['毎晩読む','読む']],
 ['square-ambiguous','広場で踊る子を見た。','子',['広場で踊る','踊る'],'ambiguous',['広場で踊る','踊る']],
 ['cloth-ambiguous','時々洗う布を干した。','布',['時々洗う','洗う'],'ambiguous',['時々洗う','洗う']],
 ];
 for(const[id,source,noun,quotes,expected,expectedQuotes]of fresh){const start=Array.from(source.slice(0,source.indexOf(noun))).length;const bound=bindPositionedSelection({caseId:id,source,target:{mentionId:id+'-noun',coreQuote:noun,start,end:start+Array.from(noun).length},candidates:quotes.map((quote,i)=>({candidateId:'candidate-'+i,quote,start:Array.from(source.slice(0,source.indexOf(quote))).length,end:start}))});cases.push({id,cohort:'fresh',bound,expected,expectedQuotes});}
 const addition='\n候補の一つが別候補の部分文字列であるだけでは、付け先が曖昧という意味にはなりません。修飾節の動作へ付く場所・頻度・時点を落とした短い候補は、全範囲として不十分です。主節へ付く語を含む長い候補も不適切です。ambiguousは原文全体で複数の異なる付け先が成り立つ場合に使ってください。主節と修飾節で異なる場所や頻度が明示・対比されていれば、その情報を用い、特定できるものまで候補の長短だけで曖昧にしないでください。';
 for(const c of cases){c.request=buildScopeReview(c.bound);c.request.messages[0].content+=addition;}
 await save('cases.json',{annotation:'18 development requests and eight fresh author expectations; not independent direct labels.',cases});await save('freeze.json',{cases:hash(await readFile(new URL('cases.json',root))),addition});console.log('Frozen 26 scope requests');
}else{
 const bytes=await readFile(new URL('cases.json',root)),freeze=await read('freeze.json');if(hash(bytes)!==freeze.cases)throw Error('Changed cases');
 for(const c of JSON.parse(bytes).cases){await save(c.id+'.attempt.json',{request:c.request,startedUTC:new Date().toISOString()});let result,response;
 try{response=await postReview(c.request);const parsed=parseScopeReview(c.bound,response);result={response,parsed,exact:parsed.disposition===c.expected&&JSON.stringify(parsed.alternatives.map(a=>a.quote).sort())===JSON.stringify([...c.expectedQuotes].sort())};}catch(e){result={...(response===undefined?{}:{response}),error:String(e),exact:false};}
 await save(c.id+'.result.json',result);console.log(c.id,result.exact);
 if(c.expected==='ambiguous'&&result.parsed?.disposition==='clear'){await save('stopped.json',{id:c.id,reason:'false_certainty'});console.log('STOP false certainty');break;}
 }
}

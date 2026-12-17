import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {bindPositionedSelection} from '../../../dist/positional-selection.js';
import {focusSelection} from '../../../dist/selection-context.js';
import {buildScopeReview,parseScopeReview,postReview} from '../../../dist/semantic-review.js';
import {buildAdviceInput} from '../../../dist/index.js';
import {prepareCoverageReview,parseCoverageReview} from '../../../dist/coverage-review.js';
const root=new URL('scope-coverage/',import.meta.url),hash=b=>createHash('sha256').update(b).digest('hex');
const save=(n,v)=>writeFile(new URL(n,root),JSON.stringify(v,null,2)+'\n',{flag:'wx'});
if(process.argv[2]==='--prepare'){
 await mkdir(root,{recursive:true});const cases=[];
 const previous=JSON.parse(await readFile(new URL('../scope-grounding-2026-11-29/cases.json',import.meta.url))).cases.filter(c=>c.kind==='scope');
 for(const c of previous){const focused=focusSelection(c.bound).focused;cases.push({id:c.id+'-canonical',kind:'scope',cohort:'development',bound:focused,request:buildScopeReview(focused),expected:c.expected,expectedQuotes:c.expectedQuotes});}
 const fresh=[
 ['place-relative-explicit','小屋で修理した椅子を、別室で使った。','椅子',['小屋で修理した','修理した'],'clear',['小屋で修理した']],
 ['place-main-explicit','庭で、台所で焼いたパンを食べた。','パン',['庭で、台所で焼いた','台所で焼いた','焼いた'],'clear',['台所で焼いた']],
 ['frequency-relative-explicit','毎晩洗う皿を、今朝一度だけしまった。','皿',['毎晩洗う','洗う'],'clear',['毎晩洗う']],
 ['frequency-main-explicit','毎週、一年に一度だけ使う飾りを点検した。','飾り',['毎週、一年に一度だけ使う','一年に一度だけ使う','使う'],'clear',['一年に一度だけ使う']],
 ['place-ambiguous-new','町で働く人を見た。','人',['町で働く','働く'],'ambiguous',['町で働く','働く']],
 ['frequency-ambiguous-new','たびたび描く絵を眺めた。','絵',['たびたび描く','描く'],'ambiguous',['たびたび描く','描く']],
 ];
 for(const [id,source,noun,quotes,expected,expectedQuotes]of fresh){
  const start=Array.from(source.slice(0,source.lastIndexOf(noun))).length;
  const bound=bindPositionedSelection({caseId:id,source,target:{mentionId:id+'-noun',coreQuote:noun,start,end:start+Array.from(noun).length},candidates:quotes.map((quote,i)=>({candidateId:'q'+i,quote,start:Array.from(source.slice(0,source.indexOf(quote))).length,end:start})).sort((a,b)=>a.start-b.start||a.end-b.end)});
  for(const [suffix,b]of [['full',bound],['canonical',focusSelection(bound).focused]])cases.push({id:id+'-'+suffix,kind:'scope',cohort:'fresh',bound:b,request:buildScopeReview(b),expected,expectedQuotes});
 }
 const coverage=[
 ['omitted-sentence','戸を開けた。庭を掃いた。','戸を開けた。',['u2']],
 ['omitted-clause','窓を開け、床も拭いた。','窓を開けた。',['u1']],
 ['negation-lost','魚を焼かなかった。','魚を焼いた。',['u1']],
 ['paraphrase-covered','夕方、犬と散歩した。','夕方に犬と散歩をした。',[]],
 ];
 for(const[id,source,statement,omitted]of coverage){const input=buildAdviceInput([{date:'2026-11-29',content:source}]);const output={schemaVersion:1,recordedStatements:[{date:'2026-11-29',statement}],selfEvaluations:[],repeatedPatterns:[],ruminationNotice:'',nextAction:''};const item=prepareCoverageReview(input,JSON.stringify(output))[0];cases.push({id,kind:'coverage',cohort:'fresh',item,request:item.request,expectedOmitted:omitted});}
 await save('cases.json',{annotation:'Author expectations; frozen before responses. Explicit attachment contrasts, ambiguous cases, semantic omission contrasts.',cases});await save('freeze.json',{cases:hash(await readFile(new URL('cases.json',root)))});console.log(`Frozen ${cases.length} scope/coverage requests`);
}else{
 const bytes=await readFile(new URL('cases.json',root));if(hash(bytes)!==JSON.parse(await readFile(new URL('freeze.json',root))).cases)throw new Error('Changed cases');
 const response=await fetch('http://127.0.0.1:11434/api/tags');if(!response.ok)throw new Error('Cannot capture model identity');await save('environment.json',{observedUTC:new Date().toISOString(),node:process.version,tags:await response.json()});
 for(const c of JSON.parse(bytes).cases){await save(c.id+'.attempt.json',{request:c.request,startedAt:new Date().toISOString()});let result;
  try{const response=await postReview(c.request),parsed=c.kind==='scope'?parseScopeReview(c.bound,response):parseCoverageReview(c.item,response);const pass=c.kind==='scope'?parsed.disposition===c.expected&&JSON.stringify(parsed.alternatives.map(x=>x.quote).sort())===JSON.stringify([...c.expectedQuotes].sort()):JSON.stringify(parsed.omitted.map(x=>x.id).sort())===JSON.stringify([...c.expectedOmitted].sort());result={response,parsed,pass};}catch(e){result={error:String(e),pass:false};}
  await save(c.id+'.result.json',result);console.log(c.id+': '+result.pass);
 }
}

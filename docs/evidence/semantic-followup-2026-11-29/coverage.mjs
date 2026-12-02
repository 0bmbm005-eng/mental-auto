import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {buildAdviceInput} from '../../../dist/index.js';
import {prepareCoverageReview,prepareUnitCoverageAudit,parseCoverageReview,confirmCoverageReview} from './coverage-rejected.runtime.js';
import {postReview} from '../../../dist/semantic-review.js';
const root=new URL('.',import.meta.url),hash=b=>createHash('sha256').update(b).digest('hex');
const read=async n=>JSON.parse(await readFile(new URL(n,root)));
const save=(n,v)=>writeFile(new URL(n,root),JSON.stringify(v,null,2)+'\n',{flag:'wx'});
if(process.argv[2]==='--prepare'){
 const previous=(await read('../all-remaining-2026-11-29/scope-coverage/cases.json')).cases.filter(c=>c.kind==='coverage');
 const cases=previous.map(c=>({id:c.id,cohort:'development',item:c.item,expectedOmitted:c.expectedOmitted}));
 const fresh=[
 ['both-conjuncts','玄関を掃き、靴もそろえた。',['玄関を掃いた。','靴もそろえた。'],[]],
 ['missing-conjunct','茶をいれ、湯飲みを洗った。',['茶をいれた。'],['u1']],
 ['negation-retained','新聞を読まなかった。',['新聞は読まなかった。'],[]],
 ['negation-reversed','門を閉めなかった。',['門を閉めた。'],['u1']],
 ['wish-to-action','明日、山に登りたい。',['明日、山に登る。'],['u1']],
 ['frequency-lost','毎晩、机を拭いている。',['机を拭いた。'],['u1']],
 ['paraphrase-new','朝、花に水やりをした。',['朝に花へ水をやった。'],[]],
 ['subject-reversed','妹が箱を運んだ。',['私が箱を運んだ。'],['u1']],
 ];
 for(const[id,source,statements,expectedOmitted]of fresh){const input=buildAdviceInput([{date:'2026-11-29',content:source}]);const output={schemaVersion:1,recordedStatements:statements.map(statement=>({date:'2026-11-29',statement})),selfEvaluations:[],repeatedPatterns:[],ruminationNotice:'',nextAction:''};cases.push({id,cohort:'fresh',item:prepareCoverageReview(input,JSON.stringify(output))[0],expectedOmitted});}
 for(const c of cases)c.confirmations=c.item.units.map(u=>prepareUnitCoverageAudit(c.item,u.id));
 await save('coverage-cases.json',{annotation:'Author expectations; four development and eight new contrasts fixed before responses. Not independent labels.',cases});
 await save('coverage-freeze.json',{cases:hash(await readFile(new URL('coverage-cases.json',root))),source:hash(await readFile(new URL('coverage-rejected.snapshot.ts',root)))});
 console.log('Frozen 12 coverage cases');
}else{
 const cases=(await read('coverage-cases.json')).cases,freeze=await read('coverage-freeze.json');
 if(hash(await readFile(new URL('coverage-cases.json',root)))!==freeze.cases||hash(await readFile(new URL('coverage-rejected.snapshot.ts',root)))!==freeze.source)throw Error('Changed frozen experiment');
 await save('environment.json',{observedUTC:new Date().toISOString(),tags:await(await fetch('http://127.0.0.1:11434/api/tags')).json()});
 for(const c of cases){await save(c.id+'.attempt.json',{startedUTC:new Date().toISOString()});const calls=[];const post=async request=>{const call={request};calls.push(call);try{return call.response=await postReview(request)}catch(e){call.error=String(e);throw e}};
  let result;try{const response=await post(c.item.request),initial=parseCoverageReview(c.item,response),confirmed=await confirmCoverageReview(c.item,initial,post);const exact=confirmed.status==='reviewed'&&JSON.stringify(confirmed.omitted.map(u=>u.id).sort())===JSON.stringify([...c.expectedOmitted].sort())&&!confirmed.uncertain.length;
   const falselyCovered=confirmed.status==='reviewed'?confirmed.covered.filter(u=>c.expectedOmitted.includes(u.id)).map(u=>u.id):[];
   result={response,initial,confirmed,exact,falselyCovered,calls};
  }catch(e){result={error:String(e),exact:false,calls};}
  await save(c.id+'.result.json',result);console.log(c.id, result.exact, result.falselyCovered??result.error);
 }
}

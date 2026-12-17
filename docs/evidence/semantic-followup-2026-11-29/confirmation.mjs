import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {buildAdviceInput} from '../../../dist/index.js';
import {prepareCoverageReview} from '../../../dist/coverage-review.js';
import {buildCoverageConfirmation,parseCoverageConfirmation} from '../../../dist/coverage-confirmation.js';
import {postReview} from '../../../dist/semantic-review.js';
const root=new URL('.',import.meta.url),hash=b=>createHash('sha256').update(b).digest('hex');
const read=async n=>JSON.parse(await readFile(new URL(n,root)));
const save=(n,v)=>writeFile(new URL(n,root),JSON.stringify(v,null,2)+'\n',{flag:'wx'});
if(process.argv[2]==='--prepare'){
 const old=(await read('coverage-cases.json')).cases;
 const cases=old.map(c=>({id:c.id,cohort:'development',item:c.item,expectedOmitted:c.expectedOmitted}));
 const fresh=[
 ['missing-notebook','鞄を開け、手帳を取り出した。',['鞄を開けた。'],['u1']],
 ['negative-light','灯りを点けなかった。',['灯りを点けた。'],['u1']],
 ['both-new','廊下を歩き、窓を閉めた。',['廊下を歩いた。','窓を閉じた。'],[]],
 ['frequency-new','週に二度、床を磨く。',['一週間に二回、床を磨く。'],[]],
 ['subject-new','弟が皿を洗った。',['姉が皿を洗った。'],['u1']],
 ['wish-new','今夜は早く寝たい。',['今夜、早めに眠りたい。'],[]],
 ];
 for(const[id,source,statements,expectedOmitted]of fresh){const input=buildAdviceInput([{date:'2026-11-29',content:source}]);const output={schemaVersion:1,recordedStatements:statements.map(statement=>({date:'2026-11-29',statement})),selfEvaluations:[],repeatedPatterns:[],ruminationNotice:'',nextAction:''};cases.push({id,cohort:'fresh',item:prepareCoverageReview(input,JSON.stringify(output))[0],expectedOmitted});}
 const units=cases.flatMap(c=>c.item.units.map(u=>({id:c.id+'-'+u.id,cohort:c.cohort,item:c.item,unitId:u.id,expected:c.expectedOmitted.includes(u.id)?'missing':'retained',request:buildCoverageConfirmation(c.item,u.id)})));
 await save('confirmation-cases.json',{annotation:'19 original units: 13 prior development units and six fresh units. Author expectations fixed before calls; no independent annotation.',cases:units});
 await save('confirmation-freeze.json',{cases:hash(await readFile(new URL('confirmation-cases.json',root))),source:hash(await readFile(new URL('../../../src/coverage-confirmation.ts',root)))});console.log('Frozen '+units.length+' units');
}else{
 const bytes=await readFile(new URL('confirmation-cases.json',root)),freeze=await read('confirmation-freeze.json');if(hash(bytes)!==freeze.cases||hash(await readFile(new URL('../../../src/coverage-confirmation.ts',root)))!==freeze.source)throw Error('Changed experiment');
 for(const c of JSON.parse(bytes).cases){await save('confirmation-'+c.id+'.attempt.json',{startedUTC:new Date().toISOString(),request:c.request});let result;
 try{const response=await postReview(c.request),parsed=parseCoverageConfirmation(c.item,c.unitId,response);result={response,parsed,exact:parsed.verdict===c.expected};}catch(e){result={error:String(e),exact:false};}
 await save('confirmation-'+c.id+'.result.json',result);console.log(c.id,result.exact);
 if(c.expected==='missing'&&result.parsed?.verdict==='retained'){await save('confirmation-stopped.json',{id:c.id,reason:'false_retention'});console.log('STOP false retention');break;}
 }
}

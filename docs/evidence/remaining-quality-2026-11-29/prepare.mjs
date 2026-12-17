import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {candidatePipeline} from '../../../dist/candidate-pipeline.js';
import {bindPositionedSelection,positionedSelectionSchema} from '../../../dist/positional-selection.js';
import {buildOllamaDailyExtractionRequest} from '../../../dist/index.js';
const root=new URL('./',import.meta.url),read=async n=>JSON.parse(await readFile(new URL(n,root),'utf8'));
const save=async(n,v)=>writeFile(new URL(n,root),JSON.stringify(v,null,2)+'\n',{flag:'wx'});
const prior=await read('../ud-candidate-eval-2026-11-29/v10-heldout/inputs.json');
const known=prior.filter(x=>['test-s175-acl-8','test-s184-acl-20','test-s189-acl-31'].includes(x.caseId));
const fresh=await read('public-inputs.json');
const previews=await candidatePipeline([...known,...fresh]);
await save('public-generation.json',previews.slice(3));
const selection=previews.slice(0,3).map((r,i)=>({id:'changed-'+(i+1),baseCaseId:r.caseId,request:r.request}));
selection.push({...selection[0],id:'repeat'});
const renamed=structuredClone(selection[0].request),bound=JSON.parse(renamed.messages[1].content);
delete bound.requestId;bound.candidates.forEach((c,i)=>c.candidateId='option-'+(99-i));
const renamedBound=bindPositionedSelection(bound);renamed.messages[1].content=JSON.stringify(renamedBound);renamed.format=positionedSelectionSchema(renamedBound);
selection.push({id:'renamed',baseCaseId:known[0].caseId,request:renamed});
const prefix='これは別の記録です。\n'.repeat(40)+known[0].source+'\n',offset=Array.from(prefix).length;
const longInput={...known[0],caseId:'long-position',source:prefix+known[0].source,target:{...known[0].target,start:known[0].target.start+offset,end:known[0].target.end+offset}};
const [long]=await candidatePipeline([longInput]);selection.push({id:'long',baseCaseId:known[0].caseId,offset,request:long.request});
for(const r of previews.slice(3,5))selection.push({id:'fresh-'+r.caseId,baseCaseId:r.caseId,request:r.request,status:r.status});
if(selection.some(r=>!r.request))throw new Error('Fixed selection subset contains abstention; preserve plan and review before execution');
await save('selection-requests.json',selection);
const texts=[
 ['wish','週末に庭の花を植え替えたい。','wish'],
 ['nonexecution','今日は棚を拭かなかった。','observation'],
 ['inference','相手は忙しいのかもしれない。','inference'],
 ['self','私は人の話を聞くのが下手だと思った。','selfEvaluation'],
 ['wish-scope','机を拭いて床を掃きたい。','wish'],
 ['negative-inference','誰かが帳面を持ち去ったとは思わない。','inference'],
 ['perception','壁の案内板を見た。','observation'],
 ['mixed','机を拭いた。\r\n外へ出たい。',null],
];
const daily=texts.map(([id,content,kind])=>({id,content,expected:kind?[{quote:content,kind}]:[{quote:'机を拭いた。',kind:'action'},{quote:'外へ出たい。',kind:'wish'}]}));
await save('daily-expected.PRIVATE.json',daily);
await save('daily-requests.json',daily.map(({id,content})=>({id,request:buildOllamaDailyExtractionRequest({date:'2026-11-29',content},'qwen3.5:9b')})));
const scenarios=[
 {id:'negative-three-days',dates:['2026-11-24','2026-11-25','2026-11-26'],days:['台所の棚を拭いた。寝室の棚を拭いた。','台所の棚は拭いていない。寝室の棚を拭いた。','寝室の棚を拭いた。'],expected:[{summary:'寝室の棚を拭く',evidenceDates:['2026-11-24','2026-11-25','2026-11-26']}]},
 {id:'reference-gap',dates:['2026-11-20','2026-11-22','2026-11-23'],days:['玄関の鏡を拭いた。','昨日と同じ鏡を拭いた。','昨日と同じ鏡を拭いた。'],expected:[]},
];
await save('pattern-specs.json',scenarios);
await save('grounded-spec.json',{dates:['2026-11-24','2026-11-25','2026-11-26'],days:['玄関の靴をそろえた。\n週末は棚を作りたい。','玄関の靴をそろえた。\n週末は棚を作りたい。','玄関の靴をそろえた。'],expectedPattern:'玄関の靴をそろえた。'});
const names=['selection-requests.json','public-generation.json','daily-requests.json','daily-expected.PRIVATE.json','pattern-specs.json','grounded-spec.json','prepare.mjs','run.mjs'];
const hashes={};for(const name of names)hashes[name]=createHash('sha256').update(await readFile(new URL(name,root))).digest('hex');
await save('run-freeze.json',{timeUTC:new Date().toISOString(),hashes,plan:{selectionRequests:8,selectionSerial:true,dailyRepetitions:2,dailyRequests:16,groundedDays:3,patternScenarios:2,maxRequests:60,noRetries:true,labels:'Known selection projections plus two fixed new external cases; daily/pattern labels authored, not independent',sourceEditsDuringRun:'Disallow changes to captured requests and run script'}});
console.log('Fixed selection8, daily16, grounded3 and pattern2-scenario evaluation');

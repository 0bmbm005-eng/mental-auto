/** Policy boundary checks; authored examples are not independent semantic labels. */
import { generateCandidates, candidatePipeline } from '../dist/candidate-pipeline.js';
const examples=[
 ['調査し原因を調べた。','原因',true],
 ['掃除し床を磨いた。','床',true],
 ['運搬し荷物を届けた。','荷物',true],
 ['確認し場所を記した。','場所',true],
 ['記録し時刻を確かめた。','時刻',true],
 ['休憩し道具を片付けた。','道具',true],
 ['調査した原因を調べた。','原因',false],
 ['整理した資料を読んだ。','資料',false],
 ['読み方を変えた。','方',false],
 ['戻り値を比べた。','値',false],
 ['目を閉じて考えた案を話した。','案',false],
 ['調査し原因を。次に調べる。','原因',false],
];
const inputs=examples.map(([source,noun],i)=>{
 const start=Array.from(source.slice(0,source.indexOf(noun))).length;
 return {caseId:'boundary-'+i,source,target:{mentionId:'target-'+i,coreQuote:noun,start,end:start+Array.from(noun).length}};
});
const generated=await generateCandidates(inputs);
let calls=0;
const results=await candidatePipeline(inputs,true,{generate:async()=>generated,post:async()=>{calls++;throw new Error('Unexpected model call');}});
for(let i=0;i<examples.length;i++){
 const expected=examples[i][2],result=results[i];
 if((result.reviewRequired===true)!==expected)throw new Error('Review boundary failed: '+inputs[i].source);
 if(expected&&(result.status!=='abstain'||result.bound.source!==inputs[i].source||!result.reasonCode))throw new Error('Lost review evidence');
}
if(calls)throw new Error('Unexpected model call');
console.log('Review boundary policy passed (6 review, 6 non-review; authored examples, no model calls)');

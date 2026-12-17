import {readFile} from 'node:fs/promises';
import {expect,it} from 'vitest';
import {evaluateCollection} from '../src/collection-evaluation.js';
const packet=await readFile('docs/evidence/review-completion-2026-11-29/human-inputs.json','utf8');
const review=JSON.parse(await readFile('docs/evidence/annotation-usability-2026-11-29/chat-review.json','utf8'));
const marker='[フォーム自動記録: r1-question-v2／後ろの苗・育てた場所の手がかり]';
function row(id:string,version=false){
 const r=structuredClone(review);r.annotator.id=id;
 if(version)r.items.find((i:{caseId:string})=>i.caseId==='r1').note=marker;
 return {responseId:id,completedCaseIds:r.items.map((i:{caseId:string})=>i.caseId),review:r,evaluation:{excluded:false,reason:null as string|null}};
}
function collection(...responses:ReturnType<typeof row>[]){return {schemaVersion:1,sourceSha256:review.sourceSha256,responses};}
it('separates r1 condition, leaves unversioned records unknown and never changes originals',()=>{
 const data=collection(row('a',true),row('b',true),row('c'));
 const before=structuredClone(data),result=evaluateCollection(packet,data,[]);
 expect(data).toEqual(before);expect(result.summary).toMatchObject({eligible:3,finished:3,answers:48});
 const r1=result.cases.find(c=>c.caseId==='r1')!;
 expect(r1.groups[0]).toMatchObject({condition:'location-v2',answered:2,comparable:2,matchedPairs:1});
 expect(r1.groups[1]).toMatchObject({condition:'unknown',answered:1,comparable:0,pairs:[]});
 expect(result.model!.every(r=>r.determinate===15&&r.cases.every(c=>c.caseId!=='r1'))).toBe(true);
 expect(result.cases.find(c=>c.caseId==='p1')!.groups[0].pairs).toHaveLength(3);
});
it('excludes configured and explicitly test-labelled records from every comparison and denominator',()=>{
 const excluded=row('excluded',true);excluded.evaluation={excluded:true,reason:'Owner test'};
 const data=collection(row('a',true),row('テスト　確認',true),excluded);
 const result=evaluateCollection(packet,data,[]);
 expect(result.summary).toEqual({records:3,excluded:2,eligible:1,answers:16,finished:1});
 expect(result.model).toHaveLength(1);expect(result.cases.every(c=>c.groups.every(g=>g.pairs.length===0))).toBe(true);
 expect(result.records.filter(r=>r.excluded)).toHaveLength(2);
});
it('does not infer a displayed question version from copied markers inside prose or from span equality',()=>{
 const r=row('a');r.review.items.find((i:{caseId:string})=>i.caseId==='r1').note='quoted '+marker;
 expect(evaluateCollection(packet,collection(r)).records[0].r1Condition).toBe('unknown');
});
it('rejects malformed exports, duplicated IDs, missing exclusion reasons and mismatched completed answers',()=>{
 const r=row('a');expect(()=>evaluateCollection(packet,collection(r,r))).toThrow();
 const missing=row('b');missing.completedCaseIds.pop();expect(()=>evaluateCollection(packet,collection(missing))).toThrow();
 const excluded=row('c');excluded.evaluation.excluded=true;expect(()=>evaluateCollection(packet,collection(excluded))).toThrow();
 expect(()=>evaluateCollection(packet,{...collection(r),sourceSha256:'changed'})).toThrow();
});
it('does not treat partial or unresolved answers as completed full reviews or invented responses',()=>{
 const r=row('partial',true);r.review.items=r.review.items.filter((i:{caseId:string})=>i.caseId==='p1');r.completedCaseIds=['p1'];
 const result=evaluateCollection(packet,collection(r));expect(result.summary).toMatchObject({finished:0,answers:1});
 expect(result.cases.find(c=>c.caseId==='r1')!.groups.every(g=>g.answered===0)).toBe(true);
});

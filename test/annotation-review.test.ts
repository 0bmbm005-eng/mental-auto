import {createHash} from 'node:crypto';
import {describe,it,expect} from 'vitest';
import {validateAnnotationReview,compareAnnotationReviews} from '../src/annotation-review.js';
const text=JSON.stringify({cases:[{caseId:'c',source:'😀昨日届いた青い箱',target:{mentionId:'box',coreQuote:'箱',start:8,end:9}}]});
const base=()=>({schemaVersion:1,sourceSha256:createHash('sha256').update(text).digest('hex'),annotator:{id:'reviewer-A',kind:'human',method:'blind-review',independenceDeclared:true},items:[{caseId:'c',decision:'annotated',spans:[{quote:'昨日届いた青い',start:1,end:8}],note:''}]});
describe('annotation review validation',()=>{
 it('validates codepoint positions without claiming verified independence',()=>{
  expect(validateAnnotationReview(text,base())).toMatchObject({annotated:1,needsReview:false,independenceDeclared:true,independenceVerified:false});
 });
 it('keeps uncertainty, missing labels, and a non-relative-clause decision distinct',()=>{
  const value=base();value.items=[];expect(validateAnnotationReview(text,value)).toMatchObject({missing:1,needsReview:true});
  value.items=[{caseId:'c',decision:'unresolved',spans:[],note:'判断できない'}];expect(validateAnnotationReview(text,value)).toMatchObject({unresolved:1,needsReview:true});
  value.items[0].decision='not-relative-clause';expect(validateAnnotationReview(text,value)).toMatchObject({notRelative:1,needsReview:false});
  value.items[0]={caseId:'c',decision:'ambiguous',spans:[{quote:'昨日届いた青い',start:1,end:8},{quote:'青い',start:6,end:8}],note:'二つの解釈'};
  expect(validateAnnotationReview(text,value)).toMatchObject({ambiguous:1,needsReview:true});
 });
 it('rejects wrong sources, duplicate or unknown cases and target-containing spans',()=>{
  for(const mutate of [
   (v:any)=>{v.sourceSha256='wrong';},(v:any)=>{v.items.push(v.items[0]);},(v:any)=>{v.items[0].caseId='other';},
   (v:any)=>{v.items[0].spans[0]={quote:'青い箱',start:6,end:9};},(v:any)=>{v.items[0].spans[0].start=2;},
   (v:any)=>{v.items[0].decision='unresolved';},(v:any)=>{v.items[0].spans[0].quote='';},
   (v:any)=>{v.annotator.kind=['human'];},(v:any)=>{v.annotator.method=['blind-review'];},
  ]){const value=base();mutate(value);expect(()=>validateAnnotationReview(text,value)).toThrow();}
 });
 it('rejects a model or assisted review declared as independent',()=>{
  const value=base();value.annotator.kind='model';expect(()=>validateAnnotationReview(text,value)).toThrow('Independent');
  value.annotator.kind='human';value.annotator.method='assisted-review';expect(()=>validateAnnotationReview(text,value)).toThrow('Independent');
  value.annotator.independenceDeclared=false;expect(validateAnnotationReview(text,value).independenceDeclared).toBe(false);
 });
});
it('compares distinct raw reviews without replacing ambiguity or missing cases with consensus',()=>{
 const a=base(),b=base();b.annotator.id='reviewer-B';
 expect(compareAnnotationReviews(text,[a,b])).toMatchObject({agreed:1,comparable:1,disagreementOrMissing:0,independenceVerified:false});
 b.items[0].spans=[{quote:'青い',start:6,end:8}];
 const r=compareAnnotationReviews(text,[a,b]);expect(r.disagreementOrMissing).toBe(1);expect(r.cases[0].answers).toHaveLength(2);
 b.items=[];expect(compareAnnotationReviews(text,[a,b]).comparable).toBe(0);
 b.annotator.id=a.annotator.id;expect(()=>compareAnnotationReviews(text,[a,b])).toThrow('Distinct');
});

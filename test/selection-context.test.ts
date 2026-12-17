import {describe,it,expect} from 'vitest';
import {bindPositionedSelection} from '../src/positional-selection.js';
import {focusSelection,restoreSelection} from '../src/selection-context.js';
function bound(prefix='',suffix='',rename=false){
 const source=prefix+'😀昨日届いた青い箱を開けた。'+suffix,offset=Array.from(prefix).length;
 return bindPositionedSelection({caseId:rename?'renamed':'case',source,target:{mentionId:rename?'other':'box',coreQuote:'箱',start:offset+8,end:offset+9},candidates:[{candidateId:rename?'z':'a',quote:'昨日届いた青い',start:offset+1,end:offset+8},{candidateId:rename?'y':'b',quote:'青い',start:offset+6,end:offset+8}]});
}
const reply=(c:ReturnType<typeof focusSelection>,id='choice2')=>JSON.stringify({caseId:c.focused.caseId,mentionId:c.focused.target.mentionId,requestId:c.focused.requestId,candidateId:id});
describe('focused selection context',()=>{
 it('uses identical model inputs despite surrounding sentences, repeated text and renamed IDs',()=>{
  const short=focusSelection(bound()),long=focusSelection(bound('別件。\n'.repeat(100)+'😀昨日届いた青い箱を開けた。\n','次の記録。',true));
  expect(long.focused).toEqual(short.focused);
  expect(restoreSelection(long,reply(long))).toMatchObject({caseId:'renamed',mentionId:'other',candidateId:'y',selectedQuote:'青い',start:long.offset+6,end:long.offset+8});
  expect(restoreSelection(long,reply(long)).requestId).toBe(long.original.requestId);
 });
 it('rejects changed context, foreign replies and an empty candidate set',()=>{
  const c=focusSelection(bound('別件。'));const response=reply(c);
  for(const mutate of [(v:any)=>{v.offset++;},(v:any)=>{v.focused.source+='別件';},(v:any)=>{v.original.candidates[1].candidateId='changed';}]){
   const value=structuredClone(c);mutate(value);expect(()=>restoreSelection(value,response)).toThrow();
  }
  expect(()=>restoreSelection(c,response.replace('choice2','foreign'))).toThrow();
  const {requestId,...input}=bound();
  expect(()=>focusSelection(bindPositionedSelection({...input,candidates:[]}))).toThrow('Abstention');
 });
 it('retains every candidate even when a caller supplies a preceding-sentence candidate',()=>{
  const original=bindPositionedSelection({caseId:'cross',source:'青い袋を見た。赤い袋を開けた。後の記録。',target:{mentionId:'second',coreQuote:'袋',start:9,end:10},candidates:[{candidateId:'blue',quote:'青い',start:0,end:2},{candidateId:'red',quote:'赤い',start:7,end:9}]});
  const c=focusSelection(original);
  expect(c.focused.candidates.map(v=>v.quote)).toEqual(['青い','赤い']);
  expect(c.focused.source).not.toContain('後の記録');
  expect(restoreSelection(c,reply(c))).toMatchObject({candidateId:'red',start:7,end:9});
 });
});

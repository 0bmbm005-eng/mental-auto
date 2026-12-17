import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {expect,it} from 'vitest';
import {validateAnnotationReview} from '../src/annotation-review.js';
// The same model runs in the browser; the existing validator checks the exported contract.
// @ts-expect-error browser source is a buildless JS module
import {createState,prefixUnits,tapUnit,addAlternative,commitAnswer,validateSavedState,importReview,validateReview} from '../scripts/annotation-tap/state.mjs';
// @ts-expect-error buildless HTML generator
import {buildTapReviewHtml} from '../scripts/annotation-tap/build.mjs';
const text=await readFile('docs/evidence/review-completion-2026-11-29/human-inputs.json','utf8');
const packet={...JSON.parse(text),sourceSha256:createHash('sha256').update(text).digest('hex')};
it('selects both directions, keeps original punctuation/newlines and advances only on confirmation',()=>{
 const state=createState(packet,'tester'),input=packet.cases[1],units=prefixUnits(input);
 state.index=1;
 let draft=tapUnit(input,state.drafts[1],units.at(-1));draft=tapUnit(input,draft,units[0]);
 expect(draft.range.quote).toBe('玄関で、拾った');expect(state.completed[1]).toBe(false);
 state.drafts[1]=draft;commitAnswer(packet,state);
 expect(state.index).toBe(2);expect(state.review.items[1].spans[0]).toEqual({quote:'玄関で、拾った',start:0,end:7});
 expect(validateAnnotationReview(text,state.review)).toMatchObject({annotated:1,unresolved:15});
 const newline=packet.cases[10],chars=prefixUnits(newline,'characters');
 expect(chars.map((c:{quote:string})=>c.quote).join('')).toBe('窓辺で育てていた\n');
 expect(tapUnit(newline,tapUnit(newline,state.drafts[10],chars[0]),chars[7]).range.quote).toBe('窓辺で育てていた');
});
it('preserves Unicode codepoint positions and allows character-level boundary choices',()=>{
 const input=packet.cases[12],units=prefixUnits(input,'characters');
 expect(units[0]).toEqual({quote:'😀',start:0,end:1});
 let draft=tapUnit(input,{alternatives:[],range:null,anchor:null},units[0]);draft=tapUnit(input,draft,units.at(-1));
 expect(draft.range).toEqual({quote:'😀港で見つけた',start:0,end:7});
 expect(()=>tapUnit(input,draft,{quote:'浮き',start:7,end:9})).toThrow();
});
it('restores unfinished taps separately from confirmed answers and keeps them out of exports',()=>{
 const state=createState(packet,'tester'),input=packet.cases[0];state.drafts[0]=tapUnit(input,state.drafts[0],prefixUnits(input)[0]);
 const restored=validateSavedState(packet,JSON.parse(JSON.stringify(state)));
 expect(restored.drafts[0].range.quote).toBeTruthy();expect(restored.review.items[0].decision).toBe('unresolved');
 expect(validateAnnotationReview(text,restored.review).annotated).toBe(0);
 commitAnswer(packet,restored);expect(restored.completed[0]).toBe(true);
 const bad=structuredClone(restored);bad.drafts[0].range.end=99;expect(()=>validateSavedState(packet,bad)).toThrow();
});
it('keeps multiple interpretations and explicit uncertainty without making up a single gold label',()=>{
 const state=createState(packet,'tester'),input=packet.cases[0],units=prefixUnits(input,'characters');
 let draft=tapUnit(input,state.drafts[0],units[0]);draft=tapUnit(input,draft,units[2]);draft=addAlternative(draft);
 draft=tapUnit(input,draft,units[3]);draft=tapUnit(input,draft,units[5]);state.drafts[0]=draft;
 commitAnswer(packet,state);commitAnswer(packet,state,'unresolved');commitAnswer(packet,state,'not-relative-clause');
 expect(validateAnnotationReview(text,state.review)).toMatchObject({ambiguous:1,notRelative:1,unresolved:14});
 expect(state.completed.slice(0,3)).toEqual([true,true,true]);
 expect(state.review.items[1].note).toContain('わからない');
});
it('imports the actual 16 human answers unchanged and rejects mixed sources and malformed ranges',async()=>{
 const human=JSON.parse(await readFile('docs/evidence/annotation-usability-2026-11-29/chat-review.json','utf8'));
 const state=importReview(packet,human);expect(state.index).toBe(16);expect(state.completed.every(Boolean)).toBe(true);expect(state.review).toEqual(human);
 expect(()=>importReview(packet,{...human,sourceSha256:'foreign'})).toThrow();
 const bad=structuredClone(human);bad.items[0].spans[0].quote='別の文';expect(()=>validateReview(packet,bad)).toThrow();
});
it('cancels the whole current draft on retapping a selected unit without changing recorded answers',()=>{
 const state=createState(packet,'tester'),input=packet.cases[0],units=prefixUnits(input,'characters');
 let draft=tapUnit(input,state.drafts[0],units[0]);draft=tapUnit(input,draft,units[2]);
 state.drafts[0]=draft;commitAnswer(packet,state);state.index=0;
 const recorded=structuredClone(state.review),completed=[...state.completed];
 draft=addAlternative(draft);draft=tapUnit(input,draft,units[3]);draft=tapUnit(input,draft,units[5]);
 expect(draft.alternatives).toHaveLength(1);expect(draft.range).not.toBeNull();
 expect(tapUnit(input,draft,units[4])).toEqual({alternatives:[],range:null,anchor:null});
 expect(state.review).toEqual(recorded);expect(state.completed).toEqual(completed);
});
it.each([5,9])('keeps nested frequency readings in either order for case %i',index=>{
 const input=packet.cases[index],units=prefixUnits(input,'characters');
 const shortStart=index===5?3:4,end=input.target.start;
 for(const starts of [[0,shortStart],[shortStart,0]]){
  const state=createState(packet,'tester');state.index=index;
  let draft=state.drafts[index];
  for(const [n,start] of starts.entries()){
   draft=tapUnit(input,draft,units[start]);draft=tapUnit(input,draft,units[end-1]);
   if(n===0)draft=addAlternative(draft);
  }
  expect(draft.alternatives).toHaveLength(1);expect(draft.anchor).toBeNull();
  state.drafts[index]=draft;commitAnswer(packet,state);
  expect(state.review.items[index].decision).toBe('ambiguous');
  expect(state.review.items[index].spans.map((s:{start:number})=>s.start).sort()).toEqual([0,shortStart]);
  expect(validateReview(packet,state.review)).toBe(state.review);
 }
});
it('packages the same input and no answer key, escapes HTML data and produces browser-local tap controls',async()=>{
 const html=await buildTapReviewHtml(text),payload=JSON.parse(html.match(/<script id="packet" type="application\/json">([\s\S]*?)<\/script>/)![1]);
 expect(payload.cases).toEqual(packet.cases);expect(payload.sourceSha256).toBe(packet.sourceSha256);
 const historical=await readFile('docs/evidence/annotation-tap-2026-11-29/human-review.html','utf8');
 expect(payload).toEqual(JSON.parse(historical.match(/<script id="packet" type="application\/json">([\s\S]*?)<\/script>/)![1]));
 expect(html).toContain('id="next"');expect(html).toContain('localStorage.setItem');expect(html).not.toContain('window.getSelection');
 const hostile={...JSON.parse(text),source:'</script><script>alert(1)</script>'};const escaped=await buildTapReviewHtml(JSON.stringify(hostile));
 expect(escaped).not.toContain('"source":"</script>');expect(escaped).toContain('\\u003c/script>');
 expect(validateAnnotationReview(text,createState(packet,'tester').review)).toMatchObject({annotated:0,unresolved:16,independenceDeclared:false});
});
it('exports confirmed answers when native share is denied and offers manual copy when clipboard is denied',async()=>{
 const vm=await import('node:vm');
 const html=await buildTapReviewHtml(text);
 class Element {
  children:Element[]=[];textContent='';value='';checked=false;hidden=false;disabled=false;dataset:Record<string,string>={};className='';
  onclick?:()=>unknown;onchange?:()=>unknown;oninput?:()=>unknown;
  append(...items:Element[]){this.children.push(...items);}replaceChildren(){this.children=[];}setAttribute(){}focus(){}select(){}click(){return this.onclick?.();}
 }
 const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]),els=new Map(ids.map(id=>[id,new Element()]));
 els.get('packet')!.textContent=html.match(/<script id="packet" type="application\/json">([\s\S]*?)<\/script>/)![1];
 let exported:File|undefined,downloads=0;
 const createElement=(tag:string)=>{const el=new Element();if(tag==='a')el.onclick=()=>{downloads++;};return el;};
 const code=html.match(/<script type="module">([\s\S]*?)<\/script>/)![1];
 vm.runInNewContext(code,{document:{getElementById:(id:string)=>els.get(id),createElement,createTextNode:(text:string)=>Object.assign(new Element(),{textContent:text})},
  localStorage:{getItem:()=>null,setItem:()=>{}},window:{scrollTo(){},confirm:()=>true},navigator:{canShare:()=>true,share:async()=>{throw Object.assign(Error('denied'),{name:'NotAllowedError'});},clipboard:{writeText:async()=>{throw Error('denied');}}},
  URL:{createObjectURL:(file:File)=>{exported=file;return 'blob:qa';},revokeObjectURL(){}},File,structuredClone,Intl,setTimeout:()=>0});
 await els.get('export-top')!.click();expect(downloads).toBe(1);
 expect(validateAnnotationReview(text,JSON.parse(await exported!.text()))).toMatchObject({annotated:0,unresolved:16});
 await els.get('copy-top')!.click();expect(els.get('copy-area')!.hidden).toBe(false);
 expect(validateAnnotationReview(text,JSON.parse(els.get('copy-data')!.value))).toMatchObject({annotated:0,unresolved:16});
 const sentence=els.get('sentence')!;await sentence.children[0].click();await els.get('confirm-single')!.click();await els.get('next')!.click();
 await els.get('export-top')!.click();expect(validateAnnotationReview(text,JSON.parse(await exported!.text()))).toMatchObject({annotated:1,unresolved:15});
});

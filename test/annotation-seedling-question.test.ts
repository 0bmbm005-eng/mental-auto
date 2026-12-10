import {readFile} from 'node:fs/promises';
import {createContext,runInContext} from 'node:vm';
import {expect,it} from 'vitest';
// @ts-expect-error HTML helper
import {applySeedlingQuestion,seedlingQuestionNote} from '../scripts/annotation-collection/seedling-question.mjs';
// @ts-expect-error browser state
import {createState,commitAnswer} from '../scripts/annotation-tap/state.mjs';
// @ts-expect-error collection builder
import {buildCollectionHtml} from '../scripts/annotation-collection/build.mjs';
it('clarifies only the second seedling and records prompt provenance only when that answer is committed',async()=>{
 const text=await readFile('docs/evidence/review-completion-2026-11-29/human-inputs.json','utf8'),packet=JSON.parse(text),state=createState(packet,'tester');
 const html=await buildCollectionHtml(text);expect(applySeedlingQuestion(html)).toBe(html);
 const code=html.slice(html.indexOf('const seedlingQuestionNote='),html.indexOf('</script></body>'));
 const elements=new Map(['question','tap-help'].map(id=>[id,{textContent:''}]));
 const ctx=createContext({packet,state,commitAnswer,$:(id:string)=>elements.get(id),render(){elements.get('question')!.textContent='original question';}});
 state.index=11;state.review.items[11].note='previous answer';runInContext(code,ctx);
 expect(elements.get('question')!.textContent).toBe('後ろの「苗」（黄色）は、どこで育てた苗ですか？');
 expect(state.review.items[11].note).toBe('previous answer');
 runInContext("commitAnswer(packet,state,'unresolved')",ctx);expect(state.review.items[11].note).toContain(seedlingQuestionNote);expect(state.review.items[11].note).toContain('理由未記入');
 state.index=0;runInContext("render();commitAnswer(packet,state,'unresolved')",ctx);expect(elements.get('question')!.textContent).toBe('original question');expect(state.review.items[0].note).not.toContain(seedlingQuestionNote);
 state.index=11;state.drafts[11].range={quote:'温室で育てた',start:10,end:16};runInContext('commitAnswer(packet,state)',ctx);
 expect(state.review.items[11].spans[0].quote).toBe('温室で育てた');expect(state.review.items[11].note).toBe(seedlingQuestionNote);
 expect(state.review.items[11].caseId).toBe('r1');expect(packet.cases[11].target.start).toBe(16);
});

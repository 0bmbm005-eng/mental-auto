import {readFile} from 'node:fs/promises';
import {createContext,runInContext} from 'node:vm';
import {randomUUID} from 'node:crypto';
import {expect,it} from 'vitest';
// @ts-expect-error browser module
import {createState} from '../scripts/annotation-tap/state.mjs';
// @ts-expect-error HTML generator
import {buildCollectionHtml} from '../scripts/annotation-collection/build.mjs';

async function entry({count=0,draft=false,check=false,session='',status=200}={}){
 const text=await readFile('docs/evidence/review-completion-2026-11-29/human-inputs.json','utf8'),packet=JSON.parse(text);
 const html=await buildCollectionHtml(text),script=await readFile('scripts/annotation-collection/modes.mjs','utf8');
 const scrolls:string[]=[],requests:string[]=[],navigations:string[]=[],actions:string[]=[];
 class Element{hidden=false;disabled=false;textContent='';onclick?:()=>unknown;scrollIntoView(){scrolls.push('scroll');}closest(){return this;}click(){if(!this.disabled&&!this.hidden)return this.onclick?.();}}
 const elements=new Map([...html.matchAll(/\bid="([^"]+)"/g)].map(m=>[m[1],new Element()]));const el=(id:string)=>elements.get(id)!;
 const state=createState(packet,'current-respondent');state.completed=state.completed.map((_:boolean,i:number)=>i<count);
 if(draft)state.drafts[0].range={quote:'玄関',start:0,end:2};
 el('review-again').onclick=()=>actions.push('review');
 const ctx=createContext({$:el,state,packet,restartFromBeginning:check,respondentSession:session,render(){},leavePractice(){actions.push('resume');},showExample(){actions.push('example');},globalThis:undefined});
 // Keep normal globals so navigation is observable without actually opening a new page.
 Object.assign(ctx,{location:{assign:(url:string)=>navigations.push(url)},crypto:{randomUUID},fetch:async(url:string)=>{requests.push(url);return new Response('{}',{status});}});
 delete ctx.globalThis;
 runInContext(script,ctx);
 return {el,state,requests,navigations,actions,scrolls,ctx};
}
it('offers an explicit first start, and uses the safe existing start endpoint without changing current answers',async()=>{
 const a=await entry();expect(a.el('new-respondent-mode').hidden).toBe(false);expect(a.el('new-respondent-mode').textContent).toBe('初めて回答する方はこちら');expect(a.el('resume-response').hidden).toBe(true);expect(a.requests).toEqual([]);
 const before=structuredClone(a.state);await a.el('new-respondent-mode').click();expect(a.requests).toEqual(['/api/new-respondent']);expect(a.navigations[0]).toMatch(/^\/\?respondent=[a-f0-9-]{36}$/);expect(a.state).toEqual(before);
 const ready=await entry({session:randomUUID()});expect(ready.el('new-respondent-mode').hidden).toBe(true);expect(ready.el('resume-response').textContent).toBe('例題・練習へ進む');ready.el('resume-response').click();expect(ready.actions).toEqual(['example']);expect(ready.requests).toEqual([]);
});
it('prioritizes saved progress, including drafts and completed reviews, and keeps other-person switching separate',async()=>{
 for(const config of [{count:4},{draft:true},{count:16}]){
  const a=await entry(config);const before=structuredClone(a.state);
  expect(a.el('new-respondent-mode').hidden).toBe(true);expect(a.el('resume-response').hidden).toBe(false);
  a.el('resume-response').click();expect(a.requests).toEqual([]);expect(a.state).toEqual(before);
  if(config.count===16){expect(a.el('resume-response').textContent).toBe('自分の回答を見直す');expect(a.actions).toEqual(['resume','review']);}else expect(a.actions).toEqual(['resume']);
  await a.el('switch-respondent').click();expect(a.requests).toEqual(['/api/new-respondent']);expect(a.navigations).toHaveLength(1);expect(a.state).toEqual(before);
 }
});
it('clearly marks unsaved checking, provides a saved-answer start, and preserves answers on failed starts',async()=>{
 const a=await entry({check:true});expect(a.el('active-mode').textContent).toContain('保存・集計されません');expect(a.el('new-respondent-mode').textContent).toBe('本番の回答を始める（保存されます）');expect(a.el('resume-response').hidden).toBe(true);
 a.el('check-mode').click();expect(a.navigations).toEqual(['/?mode=check']);expect(a.requests).toEqual([]);
 await a.el('new-respondent-mode').click();expect(a.requests).toEqual(['/api/new-respondent']);
 const failed=await entry({count:4,status:429}),before=structuredClone(failed.state);await failed.el('switch-respondent').click();expect(failed.navigations).toEqual([]);expect(failed.state).toEqual(before);expect(failed.el('switch-respondent').disabled).toBe(false);expect(failed.el('mode-notice').textContent).toContain('少し待って');
});

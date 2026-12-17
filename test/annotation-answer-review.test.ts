import {readFile} from 'node:fs/promises';
import {createContext,runInContext} from 'node:vm';
import {randomUUID} from 'node:crypto';
import {expect,it} from 'vitest';
// @ts-expect-error buildless HTML generator
import {buildCollectionHtml} from '../scripts/annotation-collection/build.mjs';

it('lists only recorded answers, preserves separate readings and special decisions, and saves an edited answer',async()=>{
 const html=await buildCollectionHtml(await readFile('docs/evidence/review-completion-2026-11-29/human-inputs.json','utf8'));
 class Element{
  children:Element[]=[];textContent='';hidden=false;disabled=false;value='';checked=false;id='';dataset={};style={};className='';onclick?:()=>unknown;
  append(...nodes:Element[]){this.children.push(...nodes);} replaceChildren(){this.children=[];} setAttribute(){} closest(){return new Element();}
  after(...nodes:Element[]){for(const node of nodes)if(node.id)els.set(node.id,node);} click(){if(!this.disabled)return this.onclick?.();}
 }
 const els=new Map([...html.matchAll(/\bid="([^"]+)"/g)].map(m=>[m[1],new Element()]));const el=(id:string)=>els.get(id)!;
 el('packet').textContent=html.match(/<script id="packet" type="application\/json">([\s\S]*?)<\/script>/)![1];
 const disk=new Map(),sent:unknown[]=[];
 const context=createContext({document:{getElementById:el,createElement:()=>new Element(),createTextNode:(textContent:string)=>Object.assign(new Element(),{textContent})},
  localStorage:{getItem:(key:string)=>disk.get(key)??null,setItem:(key:string,value:string)=>disk.set(key,value)},
  window:{scrollTo(){},addEventListener(){}},navigator:{},crypto:{randomUUID},structuredClone,Intl,setTimeout:()=>0,clearTimeout(){},
  fetch:async(url:string,options:{body:string})=>{if(url==='/api/participation')return new Response('{}');const body=JSON.parse(options.body);sent.push(body);return new Response(JSON.stringify({operationId:body.operationId,revision:body.baseRevision+1}));}});
 runInContext(html.match(/<script type="module">([\s\S]*?)<\/script>/)![1],context);
 const run=(code:string)=>runInContext(code,context),state=()=>JSON.parse(run('JSON.stringify(state)'));
 el('example-skip').click();
 // Real selection reset uses the practice label without removing the alternative-reading action.
 el('sentence').children[0].click();
 const reset=el('selection-reset');expect(reset.disabled).toBe(false);reset.click();expect(reset.disabled).toBe(true);
 expect(state().drafts[0].range).toBeNull();expect(sent).toHaveLength(0);
 expect(html).toMatch(/id="practice-selection"[^>]*><\/p><button id="practice-reset" class="text-button"/);
 expect(html).toMatch(/id="selection"[^>]*><\/div><button id="selection-reset" class="text-button"/);expect(html).toContain('ほかの読み方も答えたいとき');
 // Seed committed answers through the same existing commit path, using valid code-point spans.
 run(`for(let i=0;i<packet.cases.length;i++) { state.index=i; const units=prefixUnits(packet.cases[i],'characters').filter(u=>u.quote.trim());
 if(i===0){state.drafts[i]={alternatives:[units[0]],range:{quote:Array.from(packet.cases[i].source).slice(units[0].start,units[1].end).join(''),start:units[0].start,end:units[1].end},anchor:null};commitAnswer(packet,state);}
 else commitAnswer(packet,state,i===1?'not-relative-clause':'unresolved'); } persist(); render();`);
 expect(el('finish-view').hidden).toBe(false);expect(html).toContain('ご協力ありがとうございました。');
 const original=state(),requests=sent.length;el('review-again').click();
 expect(state()).toEqual(original);expect(sent).toHaveLength(requests);expect(el('question-view').hidden).toBe(true);
 expect(el('answers-view').hidden).toBe(false);expect(el('back').disabled).toBe(true);expect(el('answers-list').children).toHaveLength(16);
 const cards=el('answers-list').children,packet=JSON.parse(el('packet').textContent);
 expect(cards[0].children[1].textContent).toBe(packet.cases[0].source);
 expect(cards[0].children[2].textContent).toBe('複数の読み方');
 expect(cards[0].children[4].children[1].textContent).toBe(original.review.items[0].spans[0].quote);
 expect(cards[0].children[6].children[1].textContent).toBe(original.review.items[0].spans[1].quote);
 expect(cards[1].children[2].textContent).toBe('説明する部分はない');expect(cards[2].children[2].textContent).toBe('わからない');
 cards[1].children.at(-1)!.click();expect(state().index).toBe(1);expect(el('answers-view').hidden).toBe(true);
 el('sentence').children[0].click();el('confirm-single').click();el('next').click();
 expect(state().review.items[1].decision).toBe('annotated');expect(el('answers-view').hidden).toBe(false);
 await new Promise(resolve=>setTimeout(resolve,0));expect(sent).toHaveLength(1);
 expect((sent[0] as any).review.items[1].decision).toBe('annotated');
 // Uncommitted draft changes must never appear as the respondent's recorded answer.
 el('answers-list').children[0].children.at(-1)!.click();
 const individual=el('selection').children[0].children[1];expect(individual.textContent).toBe('この読み方を外す');individual.click();
 expect(state().drafts[0].alternatives).toHaveLength(0);expect(state().drafts[0].range).not.toBeNull();
 el('selection-reset').click();expect(state().drafts[0]).toEqual({alternatives:[],range:null,anchor:null});expect(el('next').disabled).toBe(true);el('back').click();
 expect(el('answers-list').children[0].children[2].textContent).toBe('複数の読み方');
 el('answers-back').click();expect(el('finish-view').hidden).toBe(false);expect(state().index).toBe(16);
 // Unicode and markup are rendered as text, never interpreted as HTML.
 run(`packet.cases[0].source='😀<img src=x onerror=alert(1)>袋';state.review.items[0].spans=[{start:1,end:6,quote:'<img '}];reviewingAnswers=true;render();`);
 expect(el('answers-list').children[0].children[1].textContent).toBe('😀<img src=x onerror=alert(1)>袋');
 expect(el('answers-list').children[0].children[4].children[1].textContent).toBe('<img ');
 // A different respondent's fresh session cannot reveal any prior answers.
 context.location={search:'?respondent='+randomUUID()};
 const other=createContext({...context});runInContext(html.match(/<script type="module">([\s\S]*?)<\/script>/)![1],other);
 runInContext('reviewingAnswers=true;render()',other);
 expect(el('answers-list').children.every(card=>card.children[2].textContent==='未回答')).toBe(true);
});

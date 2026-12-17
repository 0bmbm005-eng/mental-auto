import { readFile } from 'node:fs/promises';
import vm from 'node:vm';
import { expect, it } from 'vitest';
import { validateAnnotationReview } from '../src/annotation-review.js';

it('runs the blind form, exports honest unfinished answers and preserves codepoint spans', async () => {
 const html=await readFile('docs/evidence/all-remaining-2026-11-29/annotation-review.html','utf8');
 const packetText=await readFile('docs/evidence/semantic-boundaries-2026-11-29/annotation-inputs.json','utf8');
 const payload=JSON.parse(html.match(/<script id="packet" type="application\/json">([\s\S]*?)<\/script>/)![1]);
 expect(payload.cases).toHaveLength(15); expect(payload).not.toHaveProperty('expected'); expect(payload).not.toHaveProperty('responses');
 class Element {
   children: Element[]=[]; textContent=''; firstChild={}; value=''; checked=false; className=''; onclick?:()=>void;
   append(...children:Element[]){this.children.push(...children);} replaceChildren(){this.children=[];} click(){this.onclick?.();}
 }
 const elements=new Map(['packet','cases','reviewer','blind','status','credit','save','load'].map(id=>[id,new Element()]));
 elements.get('packet')!.textContent=JSON.stringify(payload);elements.get('reviewer')!.value='blind-tester';
 let blob:Blob|undefined; let range:unknown;
 const code=html.slice(html.lastIndexOf('<script>')+8,html.lastIndexOf('</script>'));
 vm.runInNewContext(code,{document:{getElementById:(id:string)=>elements.get(id),createElement:()=>new Element()},window:{getSelection:()=>({rangeCount:1,getRangeAt:()=>range})},Blob,URL:{createObjectURL:(b:Blob)=>{blob=b;return 'blob:test';},revokeObjectURL:()=>{}},setTimeout:(f:()=>void)=>f()});
 elements.get('save')!.click();
 let review=JSON.parse(await blob!.text());expect(validateAnnotationReview(packetText,review)).toMatchObject({unresolved:15,independenceDeclared:false,needsReview:true});
 const card=elements.get('cases')!.children[0],source=card.children[1];
 const selected=Array.from(payload.cases[0].source).slice(0,payload.cases[0].target.start).join('');
 range={startContainer:source.firstChild,endContainer:source.firstChild,startOffset:0,endOffset:selected.length};
 card.children[2].click();elements.get('blind')!.checked=true;elements.get('save')!.click();review=JSON.parse(await blob!.text());
 expect(review.items[0].spans[0]).toMatchObject({quote:selected,start:0,end:payload.cases[0].target.start});
 expect(validateAnnotationReview(packetText,review)).toMatchObject({annotated:1,unresolved:14,independenceDeclared:true,independenceVerified:false});
});

it('runs the plain-language form, highlights the exact target and allows uncertainty without a reason', async () => {
 const html=await readFile('docs/evidence/annotation-usability-2026-11-29/human-review.html','utf8');
 const packetText=await readFile('docs/evidence/review-completion-2026-11-29/human-inputs.json','utf8');
 const payload=JSON.parse(html.match(/<script id="packet" type="application\/json">([\s\S]*?)<\/script>/)![1]);
 expect(payload.cases).toHaveLength(16); expect(payload).not.toHaveProperty('expected'); expect(payload).not.toHaveProperty('responses');
 class Element {
   children: Element[]=[]; textContent=''; firstChild={}; value=''; checked=false; className=''; onclick?:()=>void;
   append(...children:Element[]){this.children.push(...children);} replaceChildren(){this.children=[];} click(){this.onclick?.();}
 }
 const elements=new Map(['packet','cases','reviewer','blind','status','credit','save','load'].map(id=>[id,new Element()]));
 elements.get('packet')!.textContent=JSON.stringify(payload);elements.get('reviewer')!.value='blind-tester';
 let blob:Blob|undefined; let range:unknown;
 const code=html.slice(html.lastIndexOf('<script>')+8,html.lastIndexOf('</script>'));
 vm.runInNewContext(code,{document:{getElementById:(id:string)=>elements.get(id),createElement:()=>new Element()},window:{getSelection:()=>({rangeCount:1,getRangeAt:()=>range})},Blob,URL:{createObjectURL:(b:Blob)=>{blob=b;return 'blob:test';},revokeObjectURL:()=>{}},setTimeout:(f:()=>void)=>f()});
 elements.get('save')!.click();
 let review=JSON.parse(await blob!.text());expect(validateAnnotationReview(packetText,review)).toMatchObject({unresolved:16,independenceDeclared:false,needsReview:true});
 const card=elements.get('cases')!.children[0],source=card.children[1];
 const selected=Array.from(payload.cases[0].source).slice(0,payload.cases[0].target.start).join('');
 range={startContainer:source.firstChild,endContainer:source.firstChild,startOffset:0,endOffset:selected.length};
 card.children[2].click();elements.get('blind')!.checked=true;elements.get('save')!.click();review=JSON.parse(await blob!.text());
 expect(review.items[0].spans[0]).toMatchObject({quote:selected,start:0,end:payload.cases[0].target.start});
 expect(validateAnnotationReview(packetText,review)).toMatchObject({annotated:1,unresolved:15,independenceDeclared:true,independenceVerified:false});

 expect(html).toContain('文法の用語を知っている必要はありません');
 expect(card.children[0].textContent).toContain('どんな');
 const marker=source.children[0];expect(marker.textContent).toBe(payload.cases[0].target.coreQuote);
 const repeated=elements.get('cases')!.children[11].children[1];
 expect(repeated.textContent).toBe(Array.from(payload.cases[11].source).slice(0,payload.cases[11].target.start).join(''));
 expect(repeated.children[0].textContent).toBe(payload.cases[11].target.coreQuote);
 // Removing a selected answer and choosing no modifier needs no free-text reason.
 const choice=card.children[4].children[0];
 (card.children[3].children[0].children[0] as Element).click();
 choice.value='not-relative-clause';(choice as Element & {onchange:()=>void}).onchange();
 elements.get('save')!.click();review=JSON.parse(await blob!.text());
 expect(validateAnnotationReview(packetText,review)).toMatchObject({notRelative:1,unresolved:15});
 expect(review.items[0].note).toContain('理由未記入');
});

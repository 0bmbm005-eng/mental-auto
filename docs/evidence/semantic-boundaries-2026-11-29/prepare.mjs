import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {buildOllamaDailyExtractionRequest} from '../../../dist/index.js';
import {focusSelection} from '../../../dist/selection-context.js';
import {positionedSelectionSchema} from '../../../dist/positional-selection.js';
const root=new URL('./',import.meta.url),read=async n=>JSON.parse(await readFile(new URL(n,root),'utf8'));
const save=async(n,v)=>writeFile(new URL(n,root),JSON.stringify(v,null,2)+'\n',{flag:'wx'});
const examples=[
 '例（自己評価は思ったを含めても自己評価）',
 '入力：私は段取りが悪いと思った。',
 '出力：[{"quote":"私は段取りが悪いと思った。","kind":"selfEvaluation"}]',
 '例（否定された推測）',
 '入力：係員が花瓶を運んだとは思わない。',
 '出力：[{"quote":"係員が花瓶を運んだとは思わない。","kind":"inference"}]',
 '例（本人の不実施）',
 '入力：今日は花瓶を運ばなかった。',
 '出力：[{"quote":"今日は花瓶を運ばなかった。","kind":"observation"}]',
].join('\n');
await save('daily-examples.json',{append:examples});
const cases=await read('../remaining-quality-2026-11-29/daily-recheck/cases.json');
await save('daily-cases.json',cases);
const daily=[];
for(let i=0;i<cases.length;i++)for(const arm of i%2?['variant','baseline']:['baseline','variant']){
 const request=buildOllamaDailyExtractionRequest({date:'2026-11-29',content:cases[i].content},'qwen3.5:9b');
 if(arm==='variant')request.messages[0].content+='\n'+examples;
 daily.push({id:cases[i].id,arm,request});
}
await save('daily-requests.json',daily);
const old=await read('../remaining-quality-2026-11-29/selection-requests.json'),selection=[];
for(const id of ['changed-1','changed-3','long']){
 const row=old.find(r=>r.id===id),original=JSON.parse(row.request.messages[1].content),context=focusSelection(original);
 const request={...row.request,messages:[row.request.messages[0],{role:'user',content:JSON.stringify(context.focused)}],format:positionedSelectionSchema(context.focused)};
 selection.push({id,context,request});
}
// The long and short location example must have exactly the same model payload.
if(JSON.stringify(selection[0].request)!==JSON.stringify(selection[2].request))throw new Error('Context isolation failed');
await save('selection-requests.json',selection);
const paths=['daily-examples.json','daily-cases.json','daily-requests.json','selection-requests.json','prepare.mjs','run.mjs','../../../src/selection-context.ts'];
const hashes={};for(const n of paths)hashes[n]=createHash('sha256').update(await readFile(new URL(n,root))).digest('hex');
await save('freeze.json',{frozenUTC:new Date().toISOString(),hashes,gate:'Adopt daily variant only if no baseline exact pass regresses and at least one fixed negative-inference failure improves; preserve all failures. Author labels, development regression, not independent or held-out.',source:'Local fictional development expectations and published UD projections; original three user annotation cases excluded.'});

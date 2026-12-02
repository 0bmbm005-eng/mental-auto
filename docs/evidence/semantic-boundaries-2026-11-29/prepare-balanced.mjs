import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {buildOllamaDailyExtractionRequest} from '../../../dist/index.js';
const root=new URL('./',import.meta.url),read=async n=>JSON.parse(await readFile(new URL(n,root),'utf8'));
await mkdir(new URL('balanced/',root));
const save=async(n,v)=>writeFile(new URL('balanced/'+n,root),JSON.stringify(v,null,2)+'\n',{flag:'wx'});
const append=(await read('daily-examples.json')).append+'\n'+[
 '例（意図を補わない知覚）','入力：廊下の掲示を見た。',
 '出力：[{"quote":"廊下の掲示を見た。","kind":"observation"}]',
 '例（否定の形でも自分の能力への評価）','入力：私は説明が上手だとは思わない。',
 '出力：[{"quote":"私は説明が上手だとは思わない。","kind":"selfEvaluation"}]',
].join('\n');
await save('examples.json',{append,reason:'The first three-example variant misclassified perception twice. Add explicit perception and negated self-evaluation contrasts. Development change, not a blind success.'});
const development=await read('daily-cases.json');
const fresh=[
 ['new-negated-belief','係の人が鍵を預かったとは思わない。','inference'],
 ['new-negative-self','私は手先が器用だとは思わない。','selfEvaluation'],
 ['new-self','自分は説明が苦手だと思った。','selfEvaluation'],
 ['new-hearing','窓の外の鐘を聞いた。','observation'],
 ['new-seeing','庭の案内札を見た。','observation'],
 ['new-wish','明日は机を拭いて棚を片付けたい。','wish'],
 ['new-nonexecution','今日は棚を片付けなかった。','observation'],
 ['new-thinking','作業の順番を検討した。','action'],
].map(([id,content,kind])=>({id,content,expected:[{quote:content,kind}]}));
await save('cases.json',{development,fresh,note:'The eight fresh fictional cases are author-labeled and fixed before responses. They are not independently annotated.'});
const requests=[];
for(const row of development){const request=buildOllamaDailyExtractionRequest({date:'2026-11-29',content:row.content},'qwen3.5:9b');request.messages[0].content+='\n'+append;requests.push({id:row.id,arm:'variant',request});}
for(let i=0;i<fresh.length;i++)for(const arm of i%2?['variant','baseline']:['baseline','variant']){
 const row=fresh[i],request=buildOllamaDailyExtractionRequest({date:'2026-11-29',content:row.content},'qwen3.5:9b');if(arm==='variant')request.messages[0].content+='\n'+append;requests.push({id:row.id,arm,request});
}
await save('requests.json',requests);
const hashes={};for(const n of ['balanced/examples.json','balanced/cases.json','balanced/requests.json','prepare-balanced.mjs','run-balanced.mjs'])hashes[n]=createHash('sha256').update(await readFile(new URL(n,root))).digest('hex');
await save('freeze.json',{frozenUTC:new Date().toISOString(),hashes,gate:'No loss of any baseline exact pass on the fixed 42 development cases or 8 fresh cases, plus improvement of a fixed negative-inference case. No retries or gold changes.'});

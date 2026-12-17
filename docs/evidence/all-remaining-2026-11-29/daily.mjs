import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { buildOllamaDailyExtractionRequest, buildAdviceDailyEvidence } from '../../../dist/index.js';
import { postReview } from '../../../dist/semantic-review.js';
const root = new URL('daily/', import.meta.url), hash = b => createHash('sha256').update(b).digest('hex');
const save = (name, v) => writeFile(new URL(name, root), JSON.stringify(v, null, 2) + '\n', { flag: 'wx' });
if (process.argv[2] === '--prepare') {
 await mkdir(root, { recursive: true });
 const fixed = JSON.parse(await readFile(new URL('../semantic-boundaries-2026-11-29/balanced-serial/cases.json', import.meta.url)));
 const summary = JSON.parse(await readFile(new URL('../semantic-boundaries-2026-11-29/balanced-serial/summary.json', import.meta.url)));
 const cases = [...fixed.development, ...fixed.fresh].map(c => ({ ...c, cohort: 'development', baseline: summary.results.find(r => r.id === c.id && r.arm === 'variant').exact }));
 const fresh = [
  ['mixed-button', 'ボタンを押したが、画面は変わらなかった。', [{quote:'ボタンを押した',kind:'action'},{quote:'画面は変わらなかった。',kind:'observation'}]],
  ['mixed-seeing', '窓を開けたが、外は見えなかった。', [{quote:'窓を開けた',kind:'action'},{quote:'外は見えなかった。',kind:'observation'}]],
  ['wish-shared', '道具を並べて、作業を始めたい。', [{quote:'道具を並べて、作業を始めたい。',kind:'wish'}]],
  ['planning-performed', '遠足の計画を作った。', [{quote:'遠足の計画を作った。',kind:'action'}]],
  ['planning-future', '遠足の計画を作る予定だ。', [{quote:'遠足の計画を作る予定だ。',kind:'wish'}]],
  ['perception-retained', '遠くの汽笛を聞いた。', [{quote:'遠くの汽笛を聞いた。',kind:'observation'}]],
 ];
 for (const [id,content,expected] of fresh) cases.push({ id,content,expected,cohort:'fresh' });
 const addition = '\n作用範囲を決めた後、独立した完了述語と別の状態述語を「が、」が結ぶ場合は二つに分け、接続の「が、」自体はどちらのquoteにも入れません。文の終わりまで引用する場合は句点も残します。「〜て、〜たい」の希望が前の動作にもかかる場合は全文をwishとし、前半だけをactionにしません。「予定・計画を立てた／作った／決めた」は計画を作成した実行済み行動です。「〜する予定だ」の未実行予定と区別してください。これらの分割規則で、知覚＝observation、否定された推測＝inference、本人の自己評価＝selfEvaluationを変更しないでください。';
 for (const c of cases) { c.request=buildOllamaDailyExtractionRequest({date:'2026-11-29',content:c.content},'qwen3.5:9b'); if (!c.request.messages[0].content.endsWith(addition)) c.request.messages[0].content += addition; }
 await save('cases.json',{annotation:'Author expectations; 50 prior development and 6 fresh, fixed before inference.',cases});
 await save('freeze.json',{cases:hash(await readFile(new URL('cases.json',root))),addition}); console.log('Frozen 56 daily cases');
} else {
 const bytes=await readFile(new URL('cases.json',root)), freeze=JSON.parse(await readFile(new URL('freeze.json',root))); if(hash(bytes)!==freeze.cases)throw new Error('Changed cases');
 for(const c of JSON.parse(bytes).cases){
  await save(`${c.id}.attempt.json`,{request:c.request,startedAt:new Date().toISOString()}); let result;
  try { const response=await postReview(c.request), actual=JSON.parse(response); buildAdviceDailyEvidence({date:'2026-11-29',content:c.content},actual); result={response,actual,exact:JSON.stringify(actual)===JSON.stringify(c.expected)}; }
  catch(e){result={error:String(e),exact:false};}
  await save(`${c.id}.result.json`,result);console.log(`${c.id}: ${result.exact}`);
  if(c.baseline&&!result.exact){await save('stopped.json',{id:c.id,reason:'prior_pass_regressed'});break;}
 }
}

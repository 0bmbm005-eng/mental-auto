import {applyQuestionLayout} from './question-layout.mjs';
import {applySeedlingQuestion} from './seedling-question.mjs';
import {readFile} from 'node:fs/promises';
import {buildTapReviewHtml} from '../annotation-tap/build.mjs';
import {operationGuideHtml,operationGuideCss} from './operation-guide.mjs';
export async function buildCollectionHtml(text,{operationGuide=true}={}){
 let html=await buildTapReviewHtml(text);
 const sync=(await readFile(new URL('./sync.mjs',import.meta.url),'utf8')).replace(/^export /gm,'');
 const client=await readFile(new URL('./client.mjs',import.meta.url),'utf8');
 const context=await readFile(new URL('./context.mjs',import.meta.url),'utf8');
 const restart=await readFile(new URL('./restart.mjs',import.meta.url),'utf8');
 const modes=await readFile(new URL('./modes.mjs',import.meta.url),'utf8');
 html=html.replace('<section id="practice-view"', '<section id="entry-card" class="card" style="max-width:720px;margin:18px auto;padding:20px" aria-label="回答の開始"><h2 id="entry-title">回答を始める方へ</h2><p id="active-mode" role="status"></p><div class="finish-actions"><button id="new-respondent-mode" type="button" class="primary">初めて回答する方はこちら</button><button id="resume-response" type="button" class="primary" hidden>回答の続きを開く</button></div><p id="entry-help" class="subtle"></p><details><summary>この端末で別の人が回答するとき</summary><p class="subtle">今ある回答は残し、別の回答として始めます。自分の続きを答えるときは押さないでください。</p><button id="switch-respondent" type="button" class="secondary">別の人の回答を始める</button></details><details><summary>画面の操作だけ試したい方へ</summary><p class="subtle">動作確認では、本番の問題に答えても保存・集計されません。</p><button id="check-mode" type="button" class="text-button">動作確認をする（回答は保存されません）</button></details><p id="mode-notice" role="status"></p></section><section id="practice-view"');
 html=html.replace('</style>','#entry-card .finish-actions button{width:100%;font-size:18px;white-space:normal}#entry-card details{margin:10px 0}#entry-card #check-mode{white-space:normal;text-align:left}</style>');
 if(operationGuide){
  html=html.replace('<section id="practice-view"',operationGuideHtml+'<section id="practice-view"');
  html=html.replace('</style>',operationGuideCss+'</style>');
  html=html.replace("img-src 'none'","img-src 'none'; media-src 'self'");
 }
 html=html.replace('</style>', '\n#full-sentence{white-space:pre-wrap;overflow-wrap:anywhere;font-size:20px;line-height:1.9;margin-bottom:0}#full-sentence mark{display:inline;padding:0;margin:0}.context-heading{font-size:16px;margin:0 0 10px}\n</style>');
 html=html.replace('<article class="card"><p id="tap-help" role="status">', '<article class="card" aria-labelledby="context-heading"><h2 id="context-heading" class="context-heading">全文</h2><p id="full-sentence"></p></article><article class="card"><h2 class="context-heading">回答欄</h2><p class="subtle">黄色い言葉が「どんなもの・どのものか」を説明している部分を選んでください。</p><p id="tap-help" role="status">');
 html=html.replace('mental-auto:annotation-tap:v1:','mental-auto:annotation-collection:v1:');
 html=html.replace("connect-src 'none'","connect-src 'self'");
 html=html.replace('回答は自動送信されません。途中でもファイルに保存できます。','「次へ」「わからない」「説明する部分はない」で回答を自動送信します。選択範囲・問題ID・匿名の回答ID・保存日時を記録します。名前やメールの入力は不要です。');
 html=html.replace('回答はこのブラウザに保存されます。依頼した人へ渡すときは、下のボタンから回答ファイルを共有してください。','回答は自動で収集されます。「サーバーに保存済み」を確認すれば完了です。ファイルを送る必要はありません。');
 html=html.replace('名前やメールの入力は不要です。','名前やメールの入力は不要です。不正な連続投稿を抑えるため、匿名のCookieと短期間の接続情報から作る識別値を使います。');
 html=html.replace('回答を保存できます','回答が終わりました');
 html=html.replace('名前・保存した回答の読み込み','ニックネーム（任意）');
 html=html.replace('同じブラウザで再開できます。別の端末に移るときは、回答ファイルを保存して読み込んでください。','同じブラウザで再開できます。回答IDはこのブラウザに保存されます。');
 html=html.replace('<script type="module">','<script type="module">'+sync+'\n');
 html=html.replace('</script></body>', '\n'+context+'\nif (restartFromBeginning) {\n'+restart+'\n} else {\n'+client+'\n}\n'+modes+'\n</script></body>');
 return applyQuestionLayout(applySeedlingQuestion(html));
}

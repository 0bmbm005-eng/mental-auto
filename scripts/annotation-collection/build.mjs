import {readFile} from 'node:fs/promises';
import {buildTapReviewHtml} from '../annotation-tap/build.mjs';
export async function buildCollectionHtml(text){
 let html=await buildTapReviewHtml(text);
 const sync=(await readFile(new URL('./sync.mjs',import.meta.url),'utf8')).replace(/^export /gm,'');
 const client=await readFile(new URL('./client.mjs',import.meta.url),'utf8');
 const context=await readFile(new URL('./context.mjs',import.meta.url),'utf8');
 const restart=await readFile(new URL('./restart.mjs',import.meta.url),'utf8');
 const modes=await readFile(new URL('./modes.mjs',import.meta.url),'utf8');
 html=html.replace('<section id="practice-view"', '<section class="card" style="max-width:720px;margin:18px auto;padding:20px" aria-label="利用モード"><h2>この端末での使い方</h2><p id="active-mode" role="status"></p><p>画面を試すときは「動作確認」。この端末を別の人へ渡すときは「新規回答者」を選んでください。</p><button id="check-mode" type="button" class="secondary">動作確認モード</button> <button id="new-respondent-mode" type="button" class="primary">新規回答者モード</button><p id="mode-notice" role="status"></p><a id="mode-login" hidden target="_top" href="/signin-with-chatgpt?return_to=%2Fadmin">所有者としてログインする</a></section><section id="practice-view"');
 html=html.replace('</style>', '\n#full-sentence{white-space:pre-wrap;overflow-wrap:anywhere;font-size:20px;line-height:1.9;margin-bottom:0}#full-sentence mark{display:inline;padding:0;margin:0}.context-heading{font-size:16px;margin:0 0 10px}\n</style>');
 html=html.replace('<article class="card"><p id="tap-help">', '<article class="card" aria-labelledby="context-heading"><h2 id="context-heading" class="context-heading">全文</h2><p id="full-sentence"></p></article><article class="card"><h2 class="context-heading">回答欄</h2><p class="subtle">黄色い言葉が「どんなもの・どのものか」を説明している部分を選んでください。</p><p id="tap-help">');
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
 return html;
}

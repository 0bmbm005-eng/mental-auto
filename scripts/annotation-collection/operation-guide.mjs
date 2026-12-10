/** Approved operation-guide entry, shown above the introductory example. */
export const operationGuideHtml = `<aside class="operation-guide" aria-label="操作方法の動画">
<p class="operation-guide-title">はじめに、動画で操作を確認</p>
<p class="operation-guide-note">選び方・選び直し方が、約25秒でわかります。</p>
<details id="operation-guide-details" ontoggle="if(!this.open)this.querySelector('video').pause()"><summary class="operation-guide-button"><span class="operation-guide-play" aria-hidden="true">▶</span><span>動画で操作方法を見る<span class="operation-guide-duration">約25秒・タップして開く</span></span></summary>
<div class="operation-guide-player"><p>再生ボタンを押してください。見終わったら、この下の例題へ進みます。</p><video id="operation-guide-video" controls playsinline preload="none" aria-label="回答画面の操作方法" src="/media/operation-guide.mp4?v=1017865071529318">動画を再生できない場合は、<a href="/media/operation-guide.mp4?v=1017865071529318">操作動画を開いてください</a>。</video></div>
</details></aside>`;
export const operationGuideCss = `
.operation-guide{max-width:720px;margin:16px auto;border:3px solid #285edb;border-radius:18px;background:#eaf1ff;padding:16px 20px;box-shadow:0 5px 18px #285edb16}
.operation-guide-title{font-size:20px;font-weight:800;line-height:1.45;margin:0;color:#16397e}.operation-guide-note{font-size:15px;line-height:1.5;margin:5px 0 12px;color:#334f76}
.operation-guide details{margin:0}.operation-guide-button{display:flex;align-items:center;gap:14px;min-height:72px;padding:12px 18px;border-radius:12px;background:#285edb;color:white;font-size:19px;font-weight:750;line-height:1.4;text-decoration:none;list-style:none}.operation-guide-button::-webkit-details-marker{display:none}.operation-guide-play{display:flex;align-items:center;justify-content:center;flex:0 0 42px;width:42px;height:42px;border-radius:50%;background:white;color:#285edb;font-size:23px;padding-left:3px}.operation-guide-duration{display:block;font-size:14px;font-weight:500;margin-top:3px}.operation-guide-player p{font-size:15px;line-height:1.6;color:#334f76}.operation-guide-player video{display:block;width:100%;max-height:65vh;background:#172b46;border-radius:10px}
@media(max-width:760px){.operation-guide{margin:14px 16px;padding:14px}.operation-guide-title{font-size:19px}.operation-guide-button{font-size:17px;padding:12px;gap:10px}.operation-guide-note{font-size:14px}}
`;

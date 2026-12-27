/**
 * Render the standalone local preview HTML for quote review without network calls.
 * @param {Array<{id: string, title: string, source: string, quote: string, span: [number, number], candidates: Array<{quote: string, span: [number, number]}>, note: string}>} cases
 */
export function renderQuoteReviewPreviewHtml(cases) {
  return `<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>引用の確認・ローカル試用</title><style>body{font:17px/1.7 system-ui;max-width:820px;margin:32px auto;padding:0 20px;background:#f5f6f8;color:#202735}article{background:white;padding:24px;border-radius:14px;margin:24px 0;border:1px solid #ddd}blockquote{margin:12px 0;padding:14px;background:#f0f4fb;border-left:4px solid #456}button{font:inherit;padding:10px;margin:6px;border-radius:8px;border:1px solid #789;background:white;cursor:pointer}button[aria-pressed=true]{background:#234d79;color:white}.status{font-weight:bold}small{color:#555}</style><h1>引用の確認</h1><p>元の引用と確認候補を比べ、用途に合う判断を選んでください。</p><p><small>ローカル試用です。選択はこの画面内だけに保持し、元データの変更・送信・自動補正はしません。再読み込みすると判断は消えます。</small></p><button type="button" id="load">保存済みJSONを読み込む</button><input type="file" id="load-file" accept="application/json,.json" hidden><p id="load-status" role="status"></p><p><small>simulated: true の試用記録だけを復元します。サーバー送信はありません。</small></p><main id="cases"></main><button type="button" id="download">確認用JSONを保存</button><p><small>保存は明示的に押したときだけ行います。試用データであり、CLIの承認入力にはなりません。</small></p><h2>試用メモ</h2><label for="feedback">判断に迷った点・表示で足りない情報</label><br><textarea id="feedback" rows="5" style="width:100%;font:inherit"></textarea><p><small>メモも送信・保存されません。</small></p><script>
const cases=${JSON.stringify(cases).replaceAll('<','\\u003c')};
const root=document.getElementById('cases');
const restoreViews=[];
const decisions=Object.fromEntries(cases.map(c=>[c.id,{partialQuoteIntended:false,decision:'unreviewed'}]));
document.getElementById('download').addEventListener('click',()=>{const report={schemaVersion:1,kind:'quote-review-preview',simulated:true,cases:cases.map(c=>({...c,...decisions[c.id]}))};const blob=new Blob([JSON.stringify(report,null,2)],{type:'application/json;charset=utf-8'});const url=URL.createObjectURL(blob);const link=document.createElement('a');link.href=url;link.download='quote-review-preview.json';link.click();URL.revokeObjectURL(url);});
for(const c of cases){const article=document.createElement('article');const add=(tag,text)=>{const e=document.createElement(tag);e.textContent=text;article.append(e);return e;};add('h2',c.title);const intentLabel=add('label','部分引用を意図しています（保留を解除しません）');const intent=document.createElement('input');intent.type='checkbox';intent.checked=false;intent.addEventListener('change',()=>{decisions[c.id].partialQuoteIntended=intent.checked;});intentLabel.append(intent);add('p','原文（黄色が選択範囲）：');const line=add('p','');const before=document.createElement('span');before.textContent=Array.from(c.source).slice(0,c.span[0]).join('');const selected=document.createElement('mark');selected.textContent=c.quote;const after=document.createElement('span');after.textContent=Array.from(c.source).slice(c.span[1]).join('');line.append(before);line.append(selected);line.append(after);add('p','確認理由：'+c.note);add('p','確認の目安：原文との対応を確かめてください。意図した部分引用なら元の引用を残し、迷った場合は保留してください。');add('h3','元の引用');add('blockquote',c.quote+' ['+c.span.join(',')+')');if(c.candidates.length){add('h3','確認候補（正解を保証しません）');for(const x of c.candidates){add('blockquote',x.quote+' ['+x.span.join(',')+')');add('p','追加される範囲：'+Array.from(c.source).slice(x.span[0],c.span[0]).join('')+Array.from(c.source).slice(c.span[1],x.span[1]).join(''));}}else add('p','確認候補：なし。元の引用を残すか、保留して原文を確認してください。');const status=add('p','未判断');status.className='status';status.setAttribute('role','status');const buttons=[];const choices=[['keep','元の引用を残す'],...c.candidates.map((_,i)=>['candidate-'+i,'確認候補'+(i+1)+'を選ぶ（試用のみ）']),['hold','保留する']];for(const [id,label]of choices){const b=add('button',label);b.type='button';b.setAttribute('aria-pressed','false');b.addEventListener('click',()=>{decisions[c.id].decision=id;for(const button of buttons)button.setAttribute('aria-pressed',String(button===b));status.textContent='試用上の判断：'+label+'（元データは変更していません）';});buttons.push(b);}const reset=add('button','判断を取り消す');reset.type='button';reset.addEventListener('click',()=>{decisions[c.id].decision='unreviewed';for(const b of buttons)b.setAttribute('aria-pressed','false');status.textContent='未判断';});restoreViews.push(()=>{intent.checked=decisions[c.id].partialQuoteIntended;const index=choices.findIndex(([id])=>id===decisions[c.id].decision);buttons.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===index)));status.textContent=index<0?'未判断':'試用上の判断：'+choices[index][1]+'（元データは変更していません）';});root.append(article);}
function restoreReport(text){
 const report=JSON.parse(text);
 if(!report||report.schemaVersion!==1||report.kind!=='quote-review-preview'||report.simulated!==true||!Array.isArray(report.cases)||report.cases.length!==cases.length)throw Error('試用JSONの形式が不正です');
 const next={};
 for(const row of report.cases){
  const c=cases.find(c=>c.id===row?.id);
  if(!c||Object.hasOwn(next,c.id)||row.source!==c.source||row.quote!==c.quote||JSON.stringify(row.span)!==JSON.stringify(c.span)||JSON.stringify(row.candidates)!==JSON.stringify(c.candidates)||typeof row.partialQuoteIntended!=='boolean'||!['unreviewed','keep','hold',...c.candidates.map((_,i)=>'candidate-'+i)].includes(row.decision))throw Error('試用JSONのケースまたは判断が不正です');
  next[c.id]={decision:row.decision,partialQuoteIntended:row.partialQuoteIntended};
 }
 Object.assign(decisions,next);restoreViews.forEach(update=>update());
}
document.getElementById('load').addEventListener('click',()=>document.getElementById('load-file').click());
document.getElementById('load-file').addEventListener('change',async(event)=>{
 const file=event.target.files[0];if(!file)return;
 const status=document.getElementById('load-status');
 try{restoreReport(await file.text());status.textContent='試用JSONを復元しました（送信なし・未保存の変更は再読み込みで消えます）';}
 catch{status.textContent='読み込めません。試用JSONの形式・ケース・判断を確認してください。現在の判断は保持しています。';}
 event.target.value='';
});
</script></html>`;
}

import { createState, validateSavedState, importReview, validateReview, prefixUnits, tapUnit, addAlternative, commitAnswer, emptyDraft } from './state.mjs';
const packet = JSON.parse(document.getElementById('packet').textContent);
const $ = id => document.getElementById(id);
const search = globalThis.location?.search ?? '';
const restartFromBeginning = /(?:^|[?&])(?:start=1|mode=check)(?:&|$)/u.test(search);
const respondentSession = /(?:^|[?&])respondent=([a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12})(?:&|$)/iu.exec(search)?.[1] ?? '';
const storageKey = 'mental-auto:annotation-tap:v1:' + packet.sourceSha256 + (respondentSession ? ':respondent:' + respondentSession : '');
const newId = () => '確認者-' + (globalThis.crypto?.randomUUID?.().slice(0, 8) ?? Math.random().toString(36).slice(2, 10));
let state = createState(packet, newId()), mode = 'words', storageProblem = false;
try { const raw = restartFromBeginning ? null : localStorage.getItem(storageKey); if (raw) state = validateSavedState(packet, JSON.parse(raw)); }
catch { storageProblem = true; }
function tell(text) { $('notice').textContent = text; }
function persist() {
  if (restartFromBeginning) { $('storage-status').textContent = '確認用：回答は保存・送信されません'; return; }
  try { localStorage.setItem(storageKey, JSON.stringify(state)); storageProblem = false; }
  catch { storageProblem = true; }
  $('storage-status').textContent = storageProblem ? '自動保存できません。閉じる前に回答を保存してください。' : 'このブラウザに自動保存';
}
function chosen(draft) { return [...draft.alternatives, ...(draft.range ? [draft.range] : [])]; }
function render() {
  const input = packet.cases[state.index], finished = !input;
  $('question-view').hidden = finished; $('finish-view').hidden = !finished; $('actions').hidden = finished;
  const count = state.completed.filter(Boolean).length;
  $('progress').textContent = finished ? '回答を保存できます' : `第${state.index + 1}問 / ${packet.cases.length}`;
  $('progress-bar').value = count; $('progress-bar').max = packet.cases.length;
  $('answered').textContent = `${count}問を記録`;
  $('back').disabled = state.index === 0;
  $('reviewer').value = state.review.annotator.id;
  $('blind').checked = state.review.annotator.independenceDeclared;
  $('character-mode').checked = mode === 'characters';
  if (finished) {
    const unsure = state.review.items.filter((item, i) => state.completed[i] && item.decision === 'unresolved').length;
    $('finish-count').textContent = `${count}問、おつかれさまでした。`;
    $('finish-detail').textContent = restartFromBeginning ? '画面の確認が終わりました。確認用の回答は保存・送信されません。' : unsure ? `「わからない」も${unsure}件、そのまま残しています。` : '選んだ範囲を記録しました。';
    return;
  }
  const draft = state.drafts[state.index], spans = chosen(draft);
  $('question').textContent = `「${input.target.coreQuote}」を説明している部分を選んでください。`;
  $('sentence').replaceChildren();
  for (const unit of prefixUnits(input, mode)) {
    if (!unit.quote.trim()) { $('sentence').append(document.createTextNode(unit.quote)); continue; }
    const button = document.createElement('button'); button.type = 'button'; button.className = 'word'; button.textContent = unit.quote;
    button.dataset.start = String(unit.start); button.dataset.end = String(unit.end);
    const selected = spans.some(s => s.start <= unit.start && s.end >= unit.end);
    button.setAttribute('aria-pressed', String(selected));
    button.onclick = () => { state.drafts[state.index] = tapUnit(input, draft, unit); tell(''); persist(); render(); };
    $('sentence').append(button);
  }
  const chars = Array.from(input.source), target = document.createElement('mark');
  target.textContent = chars.slice(input.target.start, input.target.end).join(''); $('sentence').append(target);
  const tail = document.createElement('span'); tail.className = 'sentence-tail'; tail.textContent = chars.slice(input.target.end).join(''); $('sentence').append(tail);
  $('tap-help').textContent = draft.anchor ? '次に、説明の最後の言葉をタップしてください。一つの言葉だけなら、そのまま「次へ」を押せます。' : draft.range ? '下の「選んだ部分」を確認して「次へ」を押してください。選び直す場合は最初の言葉からタップします。' : '黄色い言葉の前から、その言葉を説明している部分を選びます。説明の最初と最後を順にタップしてください。黄色い言葉は含めません。';
  $('selection').replaceChildren();
  if (!spans.length) { const empty = document.createElement('p'); empty.className = 'empty-selection'; empty.textContent = 'まだ選んでいません'; $('selection').append(empty); }
  spans.forEach((span, i) => {
    const row = document.createElement('div'); row.className = 'selected-row';
    const quote = document.createElement('span'); quote.textContent = span.quote; row.append(quote);
    const remove = document.createElement('button'); remove.type = 'button'; remove.className = 'text-button'; remove.textContent = '外す';
    remove.setAttribute('aria-label', `「${span.quote}」を外す`);
    remove.onclick = () => { if (i < draft.alternatives.length) draft.alternatives.splice(i, 1); else { draft.range = null; draft.anchor = null; } persist(); render(); };
    row.append(remove); $('selection').append(row);
  });
  $('next').disabled = spans.length === 0; $('add-reading').disabled = !draft.range;
}
function advance(special = null) {
  try { commitAnswer(packet, state, special); tell(''); persist(); render(); window.scrollTo({ top: 0, behavior: 'instant' }); }
  catch (error) { tell(error.message); }
}
$('next').onclick = () => advance();
$('unsure').onclick = () => advance('unresolved');
$('no-description').onclick = () => advance('not-relative-clause');
$('back').onclick = () => { if (state.index > 0) { state.index--; tell(''); persist(); render(); window.scrollTo({ top: 0, behavior: 'instant' }); } };
$('add-reading').onclick = () => { try { state.drafts[state.index] = addAlternative(state.drafts[state.index]); persist(); render(); } catch (error) { tell(error.message); } };
$('character-mode').onchange = () => { mode = $('character-mode').checked ? 'characters' : 'words'; render(); };
$('reviewer').oninput = () => { if ($('reviewer').value.trim()) { state.review.annotator.id = $('reviewer').value.trim(); persist(); } };
$('blind').onchange = () => { state.review.annotator.independenceDeclared = $('blind').checked; state.review.annotator.method = $('blind').checked ? 'blind-review' : 'assisted-review'; persist(); };
async function exportAnswers() {
  try {
    validateReview(packet, state.review);
    const file = new File([JSON.stringify(state.review, null, 2) + '\n'], 'annotation-review.json', { type: 'application/json' });
    if (navigator.canShare?.({ files: [file] })) {
      try { await navigator.share({ files: [file], title: 'ことばの回答' }); tell('共有操作が完了しました。'); return; }
      catch (error) { if (error.name === 'AbortError') { tell('共有を取り消しました。回答はこの画面に残っています。'); return; } }
    }
    const url = URL.createObjectURL(file), a = document.createElement('a'); a.href = url; a.download = file.name; a.click(); setTimeout(() => URL.revokeObjectURL(url), 30000);
    tell('ファイル保存を開始しました。保存できない場合は「回答をコピー」を使ってください。');
  } catch (error) { tell(error.name === 'AbortError' ? '共有を取り消しました。回答はこの画面に残っています。' : error.message); }
}
$('export').onclick = exportAnswers; $('export-top').onclick = exportAnswers;
async function copyAnswers() {
  const text = JSON.stringify(validateReview(packet, state.review), null, 2);
  try { await navigator.clipboard.writeText(text); tell('回答をコピーしました。このまま依頼した人に貼り付けて渡せます。'); }
  catch { $('copy-area').hidden = false; $('copy-data').value = text; $('copy-data').focus(); $('copy-data').select(); tell('下の回答データを長押ししてコピーできます。'); }
}
$('copy').onclick = copyAnswers; $('copy-top').onclick = copyAnswers;
$('load').onchange = async event => {
  try {
    const file = event.target.files[0]; if (!file) return;
    if (file.size > 5 * 1024 * 1024) throw Error('回答ファイルが大きすぎます。');
    const imported = importReview(packet, JSON.parse(await file.text()));
    if (state.completed.some(Boolean) && !window.confirm('現在の画面を、読み込む回答に切り替えますか？')) return;
    state = imported; persist(); render(); tell('回答を読み込みました。');
  } catch (error) { tell(error.message); }
  finally { event.target.value = ''; }
};
$('review-again').onclick = () => { state.index = 0; persist(); render(); };
$('new-review').onclick = () => {
  if (!window.confirm('この端末で別の回答を始めます。必要な回答ファイルは保存しましたか？')) return;
  state = createState(packet, newId()); persist(); render(); tell('新しい回答を始めました。');
};
$('credit').textContent = [packet.attribution, packet.license, packet.source].filter(Boolean).join(' / ');
if (storageProblem) $('storage-status').textContent = '途中保存を復元できませんでした。保存した回答ファイルを読み込めます。';
else $('storage-status').textContent = 'このブラウザに自動保存';
render();

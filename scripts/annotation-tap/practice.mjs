// Authored examples only. Practice never mutates the annotation state or submits answers.
const practiceExamples = [
  { source: '昨日焼いたパンを食べた。', target: { coreQuote: 'パン', start: 5, end: 7 },
    quote: '昨日焼いた', explanation: '「どんなパン？」への答えは「昨日焼いた」です。黄色い部分の「パン」は含みません。' },
];
let practiceIndex = 0, practiceDraft = emptyDraft(), practiceChecked = false, practiceNoDescription = false;
function showExample() {
  $('answer-app').hidden = true; $('practice-view').hidden = false;
  $('example-view').hidden = false; $('practice-exercise').hidden = true;
}
function showPractice() {
  practiceIndex = 0; practiceDraft = emptyDraft(); practiceChecked = false; practiceNoDescription = false;
  $('answer-app').hidden = true; $('practice-view').hidden = false;
  $('example-view').hidden = true; $('practice-exercise').hidden = false;
  renderPractice();
  window.scrollTo({ top: 0, behavior: 'instant' });
}
function leavePractice() {
  $('practice-view').hidden = true; $('answer-app').hidden = false;
  window.scrollTo({ top: 0, behavior: 'instant' });
}
function renderPractice() {
  const input = practiceExamples[practiceIndex];
  $('practice-progress').textContent = `練習 ${practiceIndex + 1} / ${practiceExamples.length}`;
  const units = prefixUnits(input);
  $('practice-question').textContent = units.length ? `「${input.target.coreQuote}」を説明している部分を選んでください。` : `「${input.target.coreQuote}」を説明する部分はありますか？`;
  $('practice-help').textContent = practiceNoDescription ? '「説明する部分はない」を選びました。下の「答えを確認」を押してください。' : practiceDraft.anchor
    ? '② 説明の最後の箇所をタップしてください。今選んでいる範囲をもう一度タップすると、この問題の選択をすべて取り消せます。'
    : practiceDraft.range ? '選んだ部分を見て「答えを確認」を押してください。今選んでいる範囲をもう一度タップすると、この問題の選択をすべて取り消せます。' : units.length
    ? '説明の最初と最後をタップしてください。説明がなければ「説明する部分はない」を選び、最後に「答えを確認」を押します。'
    : 'この文では、黄色い言葉の前に選べる言葉がありません。下の「説明する部分はない」を選び、「答えを確認」を押してください。';
  $('practice-sentence').replaceChildren();
  for (const unit of units) {
    const button = document.createElement('button');
    button.type = 'button'; button.className = 'word'; button.textContent = unit.quote;
    const range = practiceDraft.range;
    button.setAttribute('aria-pressed', String(Boolean(range && range.start <= unit.start && range.end >= unit.end)));
    button.onclick = () => {
      practiceDraft = tapUnit(input, practiceDraft, unit); practiceChecked = false; practiceNoDescription = false; renderPractice();
    };
    $('practice-sentence').append(button);
  }
  const chars = Array.from(input.source), target = document.createElement('mark');
  target.textContent = chars.slice(input.target.start, input.target.end).join('');
  $('practice-sentence').append(target, document.createTextNode(chars.slice(input.target.end).join('')));
  $('practice-selection').textContent = practiceNoDescription ? '説明する部分はない' : practiceDraft.range?.quote ?? 'まだ選んでいません';
  $('practice-single').hidden = !practiceDraft.anchor;
  $('practice-check').disabled = !practiceNoDescription && (!practiceDraft.range || Boolean(practiceDraft.anchor));
  $('practice-none').setAttribute('aria-pressed', String(practiceNoDescription));
  $('practice-reset').disabled = !practiceDraft.range && !practiceNoDescription;
  $('practice-feedback').hidden = !practiceChecked;
  $('practice-next').hidden = !practiceChecked;
  $('practice-next').textContent = practiceIndex + 1 === practiceExamples.length ? (state.index === 0 ? '本番の第1問へ' : '本番に戻る') : '次の練習へ';
}
function checkPractice() {
  const input = practiceExamples[practiceIndex];
  if (!practiceNoDescription && (!practiceDraft.range || practiceDraft.anchor)) return;
  const correct = practiceNoDescription ? input.quote === null : practiceDraft.range.quote === input.quote;
  practiceChecked = true;
  $('practice-feedback').textContent = (correct ? 'その答えで大丈夫です。' : '答え方を確認しましょう。') + input.explanation;
  renderPractice();
  $('practice-feedback').scrollIntoView?.({ block: 'nearest', behavior: 'smooth' });
}
$('practice-open').onclick = showPractice;
$('example-start').onclick = showPractice;
$('example-skip').onclick = leavePractice;
$('practice-skip').onclick = leavePractice;
$('practice-single').onclick = () => {
  if (!practiceDraft.anchor) return;
  practiceDraft.anchor = null; renderPractice();
};
$('practice-check').onclick = () => checkPractice();
$('practice-none').onclick = () => {
  practiceDraft = emptyDraft(); practiceNoDescription = true; practiceChecked = false; renderPractice();
};
$('practice-reset').onclick = () => { practiceDraft = emptyDraft(); practiceChecked = false; practiceNoDescription = false; renderPractice(); };
$('practice-next').onclick = () => {
  if (!practiceChecked) return;
  if (practiceIndex + 1 === practiceExamples.length) { leavePractice(); return; }
  practiceIndex++; practiceDraft = emptyDraft(); practiceChecked = false; practiceNoDescription = false; renderPractice();
};
// Earlier versions allowed skipping practice. That flag cannot bypass this introduction.
const hasRealProgress = state.completed.some(Boolean) || state.drafts.some(draft => draft.range || draft.alternatives.length);
if (!hasRealProgress) showExample();
else $('answer-app').hidden = false;

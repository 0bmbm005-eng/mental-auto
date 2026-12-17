/** Browser-local annotation state. No model predictions or proposed answer ranges. */
const decisions = ['annotated', 'ambiguous', 'not-relative-clause', 'unresolved'];
const plainObject = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const exactKeys = (value, keys) => plainObject(value) && Object.keys(value).sort().join(',') === [...keys].sort().join(',');
export function validSpan(input, span) {
  return exactKeys(span, ['quote', 'start', 'end']) && typeof span.quote === 'string' && span.quote.trim().length > 0 &&
    Number.isInteger(span.start) && Number.isInteger(span.end) && span.start >= 0 && span.start < span.end && span.end <= input.target.start &&
    Array.from(input.source).slice(span.start, span.end).join('') === span.quote;
}
export function validateReview(packet, review) {
  if (!exactKeys(review, ['schemaVersion', 'sourceSha256', 'annotator', 'items']) || review.schemaVersion !== 1 || review.sourceSha256 !== packet.sourceSha256 ||
    !exactKeys(review.annotator, ['id', 'kind', 'method', 'independenceDeclared']) || typeof review.annotator.id !== 'string' || !review.annotator.id.trim() ||
    !['human', 'model', 'author'].includes(review.annotator.kind) || !['blind-review', 'assisted-review', 'self-review'].includes(review.annotator.method) ||
    typeof review.annotator.independenceDeclared !== 'boolean' || !Array.isArray(review.items) ||
    review.annotator.independenceDeclared && (review.annotator.kind !== 'human' || review.annotator.method !== 'blind-review')) throw Error('この問題の回答ファイルではないか、形式が正しくありません。');
  const seen = new Set();
  for (const item of review.items) {
    const input = packet.cases.find(c => c.caseId === item?.caseId);
    if (!input || seen.has(item.caseId) || !exactKeys(item, ['caseId', 'decision', 'spans', 'note']) || !decisions.includes(item.decision) || typeof item.note !== 'string' || !Array.isArray(item.spans)) throw Error('回答の項目が正しくありません。');
    seen.add(item.caseId);
    if (item.spans.some(s => !validSpan(input, s)) || new Set(item.spans.map(s => `${s.start}:${s.end}`)).size !== item.spans.length) throw Error('回答の範囲が原文と一致しません。');
    if (item.decision === 'annotated' ? item.spans.length !== 1 : item.decision === 'ambiguous' ? item.spans.length < 2 || !item.note.trim() : item.spans.length !== 0 || !item.note.trim()) throw Error('回答の種類と範囲が一致しません。');
  }
  return review;
}
export function emptyDraft() { return { alternatives: [], range: null, anchor: null }; }
export function createState(packet, id) {
  return { version: 1, sourceSha256: packet.sourceSha256, index: 0,
    review: { schemaVersion: 1, sourceSha256: packet.sourceSha256,
      annotator: { id, kind: 'human', method: 'assisted-review', independenceDeclared: false },
      items: packet.cases.map(c => ({ caseId: c.caseId, decision: 'unresolved', spans: [], note: '未回答' })) },
    drafts: packet.cases.map(emptyDraft), completed: packet.cases.map(() => false) };
}
export function prefixUnits(input, mode = 'words') {
  const text = Array.from(input.source).slice(0, input.target.start).join('');
  const pieces = mode === 'characters' || typeof Intl.Segmenter !== 'function'
    ? Array.from(text) : [...new Intl.Segmenter('ja', { granularity: 'word' }).segment(text)].map(s => s.segment);
  let start = 0;
  return pieces.map(quote => { const span = { quote, start, end: start + Array.from(quote).length }; start = span.end; return span; });
}
export function tapUnit(input, draft, unit) {
  if (!validSpan(input, unit)) throw Error('黄色い言葉より前の部分を選んでください。');
  // Stored alternatives may overlap the new reading; only the active range is a cancellation target.
  if (draft.range && draft.range.start <= unit.start && draft.range.end >= unit.end) {
    return emptyDraft();
  }
  const anchor = draft.anchor;
  if (!anchor) return { ...draft, anchor: { ...unit }, range: { ...unit } };
  const start = Math.min(anchor.start, unit.start), end = Math.max(anchor.end, unit.end);
  return { ...draft, anchor: null, range: { quote: Array.from(input.source).slice(start, end).join(''), start, end } };
}
export function addAlternative(draft) {
  if (!draft.range) throw Error('先に範囲を選んでください。');
  if (draft.alternatives.some(s => s.start === draft.range.start && s.end === draft.range.end)) throw Error('同じ範囲は追加済みです。');
  return { alternatives: [...draft.alternatives, { ...draft.range }], range: null, anchor: null };
}
export function commitAnswer(packet, state, special = null) {
  const i = state.index, input = packet.cases[i], draft = state.drafts[i];
  if (!input) throw Error('問題がありません。');
  let item;
  if (special) {
    if (!['unresolved', 'not-relative-clause'].includes(special)) throw Error('回答の種類が正しくありません。');
    item = { caseId: input.caseId, decision: special, spans: [], note: special === 'unresolved' ? '回答者が「わからない」を選択（理由未記入）' : '回答者が「説明部分なし」を選択（理由未記入）' };
    state.drafts[i] = emptyDraft();
  } else {
    const spans = [...draft.alternatives, ...(draft.range ? [draft.range] : [])].filter((s, index, all) => all.findIndex(v => v.start === s.start && v.end === s.end) === index);
    if (!spans.length || spans.some(s => !validSpan(input, s))) throw Error('範囲を選ぶか、「わからない」を押してください。');
    item = { caseId: input.caseId, decision: spans.length > 1 ? 'ambiguous' : 'annotated', spans: spans.map(s => ({ ...s })), note: spans.length > 1 ? '回答者が複数の読み方を選択（理由未記入）' : '' };
  }
  state.review.items[i] = item; state.completed[i] = true; state.index = Math.min(i + 1, packet.cases.length);
  return state;
}
export function validateSavedState(packet, state) {
  if (!exactKeys(state, ['version', 'sourceSha256', 'index', 'review', 'drafts', 'completed']) || state.version !== 1 || state.sourceSha256 !== packet.sourceSha256 ||
    !Number.isInteger(state.index) || state.index < 0 || state.index > packet.cases.length || !Array.isArray(state.drafts) || state.drafts.length !== packet.cases.length ||
    !Array.isArray(state.completed) || state.completed.length !== packet.cases.length || state.completed.some(v => typeof v !== 'boolean')) throw Error('途中保存の形式が正しくありません。');
  validateReview(packet, state.review);
  if (state.review.items.length !== packet.cases.length || state.review.items.some((item, i) => item.caseId !== packet.cases[i].caseId)) throw Error('途中保存の問題順が一致しません。');
  state.drafts.forEach((draft, i) => {
    if (!exactKeys(draft, ['alternatives', 'range', 'anchor']) || !Array.isArray(draft.alternatives) || draft.alternatives.some(s => !validSpan(packet.cases[i], s)) ||
      draft.range !== null && !validSpan(packet.cases[i], draft.range) || draft.anchor !== null && !validSpan(packet.cases[i], draft.anchor)) throw Error('途中保存の選択範囲が正しくありません。');
  });
  return state;
}
export function importReview(packet, review) {
  validateReview(packet, review);
  const state = createState(packet, review.annotator.id); state.review.annotator = { ...review.annotator };
  for (const item of review.items) {
    const i = packet.cases.findIndex(c => c.caseId === item.caseId);
    state.review.items[i] = structuredClone(item);
    const spans = item.spans.map(s => ({ ...s })); state.drafts[i] = { alternatives: spans.slice(0, -1), range: spans.at(-1) ?? null, anchor: null };
    state.completed[i] = item.decision !== 'unresolved' || item.note === '回答者が「わからない」を選択（理由未記入）';
  }
  const first = state.completed.indexOf(false); state.index = first < 0 ? packet.cases.length : first;
  return state;
}

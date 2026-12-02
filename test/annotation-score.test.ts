import { createHash } from 'node:crypto';
import { describe, expect, it } from 'vitest';
import { scoreAnnotationSelections } from '../src/annotation-score.js';
import { bindPositionedSelection, parsePositionedSelection } from '../src/positional-selection.js';

const source = { caseId: 'c', source: '😀昨日届いた青い箱', target: { mentionId: 'box', coreQuote: '箱', start: 8, end: 9 } };
const packet = JSON.stringify({ cases: [source] });
const review = () => ({ schemaVersion: 1, sourceSha256: createHash('sha256').update(packet).digest('hex'),
  annotator: { id: 'human', kind: 'human', method: 'blind-review', independenceDeclared: true },
  items: [{ caseId: 'c', decision: 'annotated', spans: [{ quote: '昨日届いた青い', start: 1, end: 8 }], note: '' }] });
function output(short = false) {
  const bound = bindPositionedSelection({ ...source, candidates: [
    { candidateId: 'a', quote: '昨日届いた青い', start: 1, end: 8 }, { candidateId: 'b', quote: '青い', start: 6, end: 8 },
  ] });
  const response = JSON.stringify({ caseId: 'c', mentionId: 'box', requestId: bound.requestId, candidateId: short ? 'b' : 'a' });
  return { caseId: 'c', status: 'selected', request: { messages: [{ role: 'user', content: JSON.stringify(bound) }] },
    response, selection: parsePositionedSelection(bound, response) };
}
describe('offline annotation scoring', () => {
  it('reconstructs Unicode positions from the original response and keeps provenance unverified', () => {
    const result = scoreAnnotationSelections(packet, review(), [output()]);
    expect(result.summary).toMatchObject({ determinate: 1, matched: 1, selected: 1, candidateCovered: 1, matchRate: 1 });
    expect(result.reviewValidation.independenceVerified).toBe(false);
    expect(result.needsReview).toBe(false);
    expect(scoreAnnotationSelections(packet, review(), [output(true)]).summary).toMatchObject({ mismatched: 1, matched: 0 });
  });
  it('includes abstention, errors, and missing outputs in the determinate denominator', () => {
    const bound = bindPositionedSelection({ ...source, candidates: [] });
    const abstain = scoreAnnotationSelections(packet, review(), [{ caseId: 'c', status: 'abstain', bound }]);
    expect(abstain.summary).toMatchObject({ determinate: 1, abstained: 1, candidateCovered: 0, matchRate: 0, matchRateAmongSelected: null });
    expect(scoreAnnotationSelections(packet, review(), [{ ...output(), status: 'error' }]).summary.errors).toBe(1);
    expect(scoreAnnotationSelections(packet, review(), []).summary).toMatchObject({ missing: 1, matchRate: 0 });
  });
  it('keeps ambiguous alternatives, unresolved, and no-relative-clause outside exact span agreement', () => {
    const value = review();
    value.items[0].decision = 'ambiguous'; value.items[0].note = '二つの解釈';
    value.items[0].spans.push({ quote: '青い', start: 6, end: 8 });
    const result = scoreAnnotationSelections(packet, value, [output(true)]);
    expect(result.cases[0].outcome).toBe('ambiguous-alternative-match');
    expect(result.summary).toMatchObject({ determinate: 0, unscored: 1, matched: 0, matchRate: null });
    for (const decision of ['not-relative-clause', 'unresolved']) {
      value.items[0] = { caseId: 'c', decision, spans: [], note: '人手判断' };
      const bound = bindPositionedSelection({ ...source, candidates: [] });
      expect(scoreAnnotationSelections(packet, value, [{ caseId: 'c', status: 'abstain', bound }]).summary.matched).toBe(0);
    }
  });
  it('rejects preview, duplicate, unknown, tampered input and forged reconstructed selections', () => {
    expect(() => scoreAnnotationSelections(packet, review(), [output(), output()])).toThrow('duplicate');
    for (const mutate of [
      (row: any) => { row.status = 'preview'; },
      (row: any) => { row.caseId = 'unknown'; },
      (row: any) => { row.selection.start = 0; },
      (row: any) => { row.response = '{}'; },
      (row: any) => { row.contextOffset = 0; },
      (row: any) => { const b = JSON.parse(row.request.messages[0].content); b.source = '別の原文'; row.request.messages[0].content = JSON.stringify(b); },
      (row: any) => { const b = JSON.parse(row.request.messages[0].content); b.target.extra = 'changed'; row.request.messages[0].content = JSON.stringify(b); },
    ]) {
      const row = output(); mutate(row);
      expect(() => scoreAnnotationSelections(packet, review(), [row])).toThrow();
    }
    const value = review(); value.sourceSha256 = 'wrong';
    expect(() => scoreAnnotationSelections(packet, value, [output()])).toThrow();
  });
});

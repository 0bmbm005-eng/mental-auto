import { createHash } from 'node:crypto';
import { describe, expect, it } from 'vitest';
import { compareDecoratedReviews, compareDecoratedSelections, validateDecorationPolicy } from '../src/annotation-decoration.js';
import { scoreAnnotationSelections } from '../src/annotation-score.js';
import { bindPositionedSelection, parsePositionedSelection } from '../src/positional-selection.js';

const input = { caseId: 'c', source: '😀読んだ本', target: { mentionId: 'book', coreQuote: '本', start: 4, end: 5 } };
const packet = JSON.stringify({ cases: [input] });
const sha = createHash('sha256').update(packet).digest('hex');
const policy = () => ({ schemaVersion: 1, sourceSha256: sha, policyId: 'declared-decoration-v1',
  decorations: [{ caseId: 'c', span: { start: 0, end: 1, quote: '😀' }, reason: '文頭の装飾として指定' }] });
const review = (emoji = true, id = 'A') => ({ schemaVersion: 1, sourceSha256: sha,
  annotator: { id, kind: 'human', method: 'blind-review', independenceDeclared: true },
  items: [{ caseId: 'c', decision: 'annotated', spans: [emoji ? { start: 0, end: 4, quote: '😀読んだ' } : { start: 1, end: 4, quote: '読んだ' }], note: '' }] });
function row(emoji = false) {
  const bound = bindPositionedSelection({ ...input, candidates: [
    { candidateId: 'a', start: 0, end: 4, quote: '😀読んだ' }, { candidateId: 'b', start: 1, end: 4, quote: '読んだ' },
  ] });
  const response = JSON.stringify({ caseId: 'c', mentionId: 'book', requestId: bound.requestId, candidateId: emoji ? 'a' : 'b' });
  return { caseId: 'c', status: 'selected', bound, response, selection: parsePositionedSelection(bound, response) };
}
describe('explicit decoration comparison', () => {
  it('preserves raw scores, original quotes and source positions in both directions', () => {
    for (const emoji of [true, false]) {
      const human = review(emoji), output = [row(!emoji)], before = JSON.stringify({ human, output });
      const raw = scoreAnnotationSelections(packet, human, output), snapshot = JSON.stringify(raw);
      const result = compareDecoratedSelections(packet, raw, policy());
      expect(raw.summary.matched).toBe(0);
      expect(result.summary).toMatchObject({ determinate: 1, matched: 1 });
      expect(result.cases[0].rawOutcome).toBe('mismatch');
      expect(result.cases[0].selected?.segments).toEqual([{ start: 1, end: 4, quote: '読んだ' }]);
      expect(JSON.stringify(raw)).toBe(snapshot);
      expect(JSON.stringify({ human, output })).toBe(before);
    }
  });
  it('never removes undeclared emoji or words and rejects tampered policy positions', () => {
    const raw = scoreAnnotationSelections(packet, review(), [row()]);
    expect(compareDecoratedSelections(packet, raw, { ...policy(), decorations: [] }).summary.matched).toBe(0);
    for (const mutate of [
      (p: any) => { p.sourceSha256 = 'wrong'; },
      (p: any) => { p.decorations[0].caseId = 'unknown'; },
      (p: any) => { p.decorations[0].span.quote = '別'; },
      (p: any) => { p.decorations[0].span = { start: 1, end: 4, quote: '読んだ' }; },
      (p: any) => { p.decorations[0].span = { start: 0, end: 2, quote: '😀読' }; },
      (p: any) => { p.decorations[0].span = { start: 4, end: 5, quote: '本' }; },
      (p: any) => { p.decorations.push(p.decorations[0]); },
      (p: any) => { p.decorations[0].reason = ''; },
    ]) { const p = policy(); mutate(p); expect(() => validateDecorationPolicy(packet, p)).toThrow(); }
  });
  it('keeps abstention, errors and missing outputs in the determinate denominator', () => {
    const bound = bindPositionedSelection({ ...input, candidates: [] });
    for (const [outputs, key] of [
      [[{ caseId: 'c', status: 'abstain', bound }], 'abstained'],
      [[{ ...row(), status: 'error' }], 'errors'], [[], 'missing'],
    ] as const) {
      const raw = scoreAnnotationSelections(packet, review(), outputs);
      const result = compareDecoratedSelections(packet, raw, policy());
      expect(result.summary).toMatchObject({ determinate: 1, matched: 0, [key]: 1 });
    }
  });
  it('reports ambiguous alternatives separately and never counts empty normalized text', () => {
    const human = review(); human.items[0].decision = 'ambiguous'; human.items[0].note = '二つの境界';
    human.items[0].spans.push({ start: 0, end: 1, quote: '😀' });
    const result = compareDecoratedSelections(packet, scoreAnnotationSelections(packet, human, [row()]), policy());
    expect(result.summary).toMatchObject({ determinate: 0, matched: 0, ambiguous: 1, ambiguousMatched: 1 });
    human.items[0] = { caseId: 'c', decision: 'annotated', spans: [{ start: 0, end: 1, quote: '😀' }], note: '' };
    const bound = bindPositionedSelection({ ...input, candidates: [{ candidateId: 'only', start: 0, end: 1, quote: '😀' }] });
    const response = JSON.stringify({ caseId: 'c', mentionId: 'book', requestId: bound.requestId, candidateId: 'only' });
    expect(compareDecoratedSelections(packet, scoreAnnotationSelections(packet, human, [{ caseId: 'c', status: 'selected', bound,
      response, selection: parsePositionedSelection(bound, response) }]), policy()).summary.matched).toBe(0);
  });
  it('separates human raw agreement, decoration agreement and missing answers', () => {
    const a = review(true), b = review(false, 'B');
    const result = compareDecoratedReviews(packet, [a, b], policy());
    expect(result.raw.agreed).toBe(0);
    expect(result.decorationComparison).toMatchObject({ agreed: 1, comparable: 1, independenceVerified: false });
    b.items = [];
    expect(compareDecoratedReviews(packet, [a, b], policy()).decorationComparison).toMatchObject({ agreed: 0, comparable: 0 });
    expect(() => compareDecoratedReviews(packet, [a, { ...a }], policy())).toThrow('Distinct');
  });
  it('keeps repeated equal text at different original positions distinct', () => {
    const repeated = { caseId: 'c', source: '😀読んだ読んだ本', target: { mentionId: 'book', coreQuote: '本', start: 7, end: 8 } };
    const text = JSON.stringify({ cases: [repeated] }), sourceSha256 = createHash('sha256').update(text).digest('hex');
    const a = review(true), b = review(false, 'B'); a.sourceSha256 = b.sourceSha256 = sourceSha256;
    b.items[0].spans = [{ start: 4, end: 7, quote: '読んだ' }];
    expect(compareDecoratedReviews(text, [a, b], { ...policy(), sourceSha256 }).decorationComparison.agreed).toBe(0);
  });
  it('does not remove a partially selected multi-codepoint emoji', () => {
    const decorated = { caseId: 'c', source: '👩‍🔬読んだ本', target: { mentionId: 'book', coreQuote: '本', start: 6, end: 7 } };
    const text = JSON.stringify({ cases: [decorated] }), sourceSha256 = createHash('sha256').update(text).digest('hex');
    const a = review(true), b = review(false, 'B'); a.sourceSha256 = b.sourceSha256 = sourceSha256;
    a.items[0].spans = [{ start: 0, end: 6, quote: '👩‍🔬読んだ' }];
    b.items[0].spans = [{ start: 2, end: 6, quote: '🔬読んだ' }];
    const p = { ...policy(), sourceSha256, decorations: [{ caseId: 'c', span: { start: 0, end: 3, quote: '👩‍🔬' }, reason: '明示した装飾' }] };
    expect(compareDecoratedReviews(text, [a, b], p).decorationComparison.agreed).toBe(0);
    b.items[0].spans = [{ start: 3, end: 6, quote: '読んだ' }];
    expect(compareDecoratedReviews(text, [a, b], p).decorationComparison.agreed).toBe(1);
  });
});

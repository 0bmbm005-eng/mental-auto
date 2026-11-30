import { expect, it } from 'vitest';
import { buildAdviceDailyEvidence } from '../src/index.js';
import { prepareWishScopeReviews, parseWishScopeReview, applyWishScopeReviews } from '../src/wish-scope-review.js';
const source = '😀道具を並べて、作業を始めたい。';
const evidence = buildAdviceDailyEvidence({ date: '2026-11-29', content: source }, [{ quote: '道具を並べて', kind: 'action' }, { quote: '作業を始めたい。', kind: 'wish' }]);
it('binds the adjacent pair to its exact source span with code point positions and preserves intervening punctuation', () => {
  const [item] = prepareWishScopeReviews(source, evidence, 'custom-model');
  expect(item).toMatchObject({ start: 1, end: Array.from(source).length, quote: '道具を並べて、作業を始めたい。' });
  expect(item.request.model).toBe('custom-model');
  expect(JSON.parse(item.request.messages[1].content).source).toBe(source);
  expect(applyWishScopeReviews(evidence, [{ item, decision: 'shared-wish' }])).toEqual([{ quote: item.quote, kind: 'wish' }]);
  expect(evidence).toHaveLength(2);
});
it('retains a confirmed separate pair and never changes already whole wishes or separate sentences', () => {
  const [item] = prepareWishScopeReviews(source, evidence, 'model');
  expect(applyWishScopeReviews(evidence, [{ item, decision: 'separate' }])).toEqual(evidence.map(({ quote, kind }) => ({ quote, kind })));
  const complete = buildAdviceDailyEvidence({ date: '2026-11-29', content: '道具を並べた。作業を始めたい。' }, [{ quote: '道具を並べた。', kind: 'action' }, { quote: '作業を始めたい。', kind: 'wish' }]);
  expect(prepareWishScopeReviews('道具を並べた。作業を始めたい。', complete, 'model')).toEqual([]);
  expect(prepareWishScopeReviews(source, buildAdviceDailyEvidence({ date: '2026-11-29', content: source }, [{ quote: source, kind: 'wish' }]), 'model')).toEqual([]);
});
it('rejects ambiguous repeated positions, uncertain decisions, cross-bound responses and overlapping applications', () => {
  const [item] = prepareWishScopeReviews(source, evidence, 'model');
  expect(() => prepareWishScopeReviews(source + source, evidence, 'model')).toThrow('positions are ambiguous');
  expect(() => parseWishScopeReview(item, JSON.stringify({ reviewId: 'foreign', decision: 'shared-wish' }))).toThrow();
  expect(() => applyWishScopeReviews(evidence, [{ item, decision: 'uncertain' }])).toThrow('human review');
  expect(() => applyWishScopeReviews(evidence, [{ item, decision: 'separate' }, { item, decision: 'separate' }])).toThrow();
});

import { expect, it } from 'vitest';
import { buildAdviceInput } from '../src/index.js';
import { prepareCoverageReview } from '../src/coverage-review.js';
import { buildCoverageConfirmation, parseCoverageConfirmation } from '../src/coverage-confirmation.js';

const input = buildAdviceInput([{ date: '2026-11-29', content: '😀窓を開け、床を拭いた。もう休みたい。' }]);
const output = JSON.stringify({ schemaVersion: 1, recordedStatements: [{ date: '2026-11-29', statement: '窓を開けた。' }], selfEvaluations: [], repeatedPatterns: [], ruminationNotice: '', nextAction: '床を拭いては。' });
const item = prepareCoverageReview(input, output)[0];
it('binds an entire original unit to retained claims and excludes proposed advice', () => {
  const request = buildCoverageConfirmation(item, 'u1');
  expect(JSON.parse(request.messages[1].content)).toEqual({ coverageId: item.coverageId, unitId: 'u1', originalSentence: '😀窓を開け、床を拭いた。', retainedStatements: ['窓を開けた。'] });
  expect(() => buildCoverageConfirmation(item, 'foreign')).toThrow();
});
it('requires a literal missing detail and rejects cross-unit, cross-source and inconsistent verdicts', () => {
  const response = { coverageId: item.coverageId, unitId: 'u1', verdict: 'missing', missingQuotes: ['床を拭いた。'] };
  expect(parseCoverageConfirmation(item, 'u1', JSON.stringify(response)).missingQuotes).toEqual(['床を拭いた。']);
  for (const patch of [{ unitId: 'u2' }, { coverageId: 'foreign' }, { missingQuotes: ['掃除した。'] }, { missingQuotes: [] }, { missingQuotes: ['床を拭いた。', '床を拭いた。'] }, { verdict: 'retained' }])
    expect(() => parseCoverageConfirmation(item, 'u1', JSON.stringify({ ...response, ...patch }))).toThrow();
  expect(() => parseCoverageConfirmation(item, 'u1', JSON.stringify(response).replace('"verdict":', '"verdict":"retained","verdict":'))).toThrow();
});

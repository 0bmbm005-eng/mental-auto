import { expect, it, vi } from 'vitest';
import { auditAdvice, prepareAdviceAudit, parseClaimReview, sourceUnits, requiresReferenceReview } from '../src/advice-audit.js';
import { buildAdviceInput, runCli } from '../src/index.js';
import { bindPositionedSelection } from '../src/positional-selection.js';
import { buildScopeReview, parseScopeReview } from '../src/semantic-review.js';
import { candidatePipeline } from '../src/candidate-pipeline.js';

const input = buildAdviceInput([{ date: '2026-11-28', content: '😀窓を拭かなかった。\n翌日は拭きたい。' }, { date: '2026-11-29', content: '窓を拭いた。' }]);
const output = { schemaVersion: 1, recordedStatements: [{ date: '2026-11-28', statement: '窓を拭いた。' }], selfEvaluations: [], repeatedPatterns: [{ summary: '窓を拭いた。', evidenceDates: ['2026-11-28', '2026-11-29'] }], ruminationNotice: '', nextAction: '' };
const content = JSON.stringify(output);
it('keeps full negated units and Unicode positions, audits every pattern date and previews without sending', async () => {
  const post = vi.fn(); const preview = await auditAdvice(input, content, false, post);
  expect(post).not.toHaveBeenCalled(); expect(preview.requests).toHaveLength(3);
  expect(preview.requests[0].units[0]).toEqual({ id: 'u1', quote: '😀窓を拭かなかった。', start: 0, end: 10 });
  expect(sourceUnits('文。文。')).toEqual([{ id: 'u1', quote: '文。', start: 0, end: 2 }, { id: 'u2', quote: '文。', start: 2, end: 4 }]);
  expect(preview.excludedFields).toEqual([]);
});
it('rejects malformed batch before sending, invalid references, empty support and duplicate keys', async () => {
  const post = vi.fn();
  await expect(auditAdvice({ ...input, logs: [...input.logs, input.logs[0]], logCount: 3 }, content, true, post)).rejects.toThrow();
  await expect(auditAdvice(input, JSON.stringify({ ...output, recordedStatements: [{ date: '2026-11-30', statement: 'x' }] }), true, post)).rejects.toThrow();
  expect(post).not.toHaveBeenCalled();
  const item = prepareAdviceAudit(input, content).requests[0];
  for (const evidenceIds of [[], ['u99'], ['u1', 'u1']]) expect(() => parseClaimReview(item, JSON.stringify({ auditId: item.auditId, verdict: 'supported', evidenceIds }))).toThrow();
  expect(() => parseClaimReview(item, `{"auditId":"${item.auditId}","verdict":"supported","verdict":"unsupported","evidenceIds":[]}`)).toThrow();
});
it('aggregates per-date rejection and preserves missing citations without claiming semantic completeness', async () => {
  const result = await auditAdvice(input, content, true, async request => {
    const p = JSON.parse(request.messages[1].content);
    return JSON.stringify({ auditId: p.auditId, verdict: p.claim.date === '2026-11-28' ? 'unsupported' : 'supported', evidenceIds: ['u1'] });
  });
  if (result.status !== 'reviewed') throw new Error('expected run');
  expect(result.groups.map(g => g.verdict)).toEqual(['unsupported', 'unsupported']);
  expect(result.coverage[0].uncitedUnits.map(u => u.quote)).toEqual(['翌日は拭きたい。']);
  const failed = await auditAdvice(input, content, true, async () => { throw new Error('offline'); });
  expect(failed.status === 'reviewed' && failed.groups.every(g => g.verdict === 'error')).toBe(true);
});
it('requires a separate countercheck for support and fails closed if it is uncertain or unavailable', async () => {
  const single = JSON.stringify({ ...output, repeatedPatterns: [] });
  const calls: string[] = [];
  const result = await auditAdvice(input, single, true, async request => {
    const p = JSON.parse(request.messages[1].content); calls.push(request.messages[0].content);
    expect(p).not.toHaveProperty('verdict');
    return JSON.stringify({ auditId: p.auditId, verdict: calls.length === 1 ? 'supported' : 'uncertain', evidenceIds: ['u1'] });
  });
  expect(calls).toHaveLength(2); expect(calls[0]).not.toBe(calls[1]);
  expect(result.status === 'reviewed' && result.groups[0].verdict).toBe('uncertain');
  let n = 0;
  const failed = await auditAdvice(input, single, true, async request => {
    if (++n === 2) throw new Error('countercheck unavailable');
    return JSON.stringify({ auditId: JSON.parse(request.messages[1].content).auditId, verdict: 'supported', evidenceIds: ['u1'] });
  });
  expect(failed.status === 'reviewed' && failed.groups[0].verdict).toBe('error');
});
it('does not certify a resolved object merely because both reviewers support an anaphoric claim', async () => {
  const ambiguous = buildAdviceInput([{ date: '2026-11-28', content: '傘と杖を並べた。それを持った。' }]);
  const text = JSON.stringify({ ...output, recordedStatements: [{ date: '2026-11-28', statement: '杖を持った。' }], repeatedPatterns: [] });
  expect(requiresReferenceReview(prepareAdviceAudit(ambiguous, text).requests[0])).toBe(true);
  const result = await auditAdvice(ambiguous, text, true, async r => JSON.stringify({ auditId: JSON.parse(r.messages[1].content).auditId, verdict: 'supported', evidenceIds: ['u1', 'u2'] }));
  expect(result.status === 'reviewed' && result.groups[0].verdict).toBe('uncertain');
});

const correctBound = bindPositionedSelection({ caseId: 'scope', source: '毎週磨く鏡を運ぶ。', target: { mentionId: 'mirror', coreQuote: '鏡', start: 4, end: 5 }, candidates: [{ candidateId: 'all', quote: '毎週磨く', start: 0, end: 4 }, { candidateId: 'short', quote: '磨く', start: 2, end: 4 }] });
it('scope review validates bound IDs, cardinality, identity and duplicate JSON keys', () => {
  expect(buildScopeReview(correctBound).messages[1].content).not.toContain('proposedSelection');
  for (const [disposition, candidateIds] of [['clear', []], ['ambiguous', ['all']], ['not-relative', ['all']], ['clear', ['missing']]] as const)
    expect(() => parseScopeReview(correctBound, JSON.stringify({ requestId: correctBound.requestId, disposition, candidateIds }))).toThrow();
  expect(parseScopeReview(correctBound, JSON.stringify({ requestId: correctBound.requestId, disposition: 'ambiguous', candidateIds: ['all', 'short'] })).alternatives).toHaveLength(2);
});
it('abstains on ambiguous or disagreeing review, never silently substitutes, and leaves default unchanged', async () => {
  const { requestId, candidates, ...source } = correctBound;
  const generate = async () => [{ caseId: source.caseId, candidates }];
  const post = async () => JSON.stringify({ caseId: source.caseId, mentionId: source.target.mentionId, requestId, candidateId: 'all' });
  for (const [disposition, candidateIds, status] of [['clear', ['all'], 'selected'], ['clear', ['short'], 'abstain'], ['ambiguous', ['all', 'short'], 'abstain']] as const) {
    const result = await candidatePipeline([source], false, { generate, post, reviewPost: async request => {
      const data = JSON.parse(request.messages[1].content);
      return JSON.stringify({ requestId: data.requestId, disposition, candidateIds: candidateIds.map(id => data.candidates.find((c: { quote: string }) => c.quote === correctBound.candidates.find(c => c.candidateId === id)!.quote).candidateId) });
    } }, { reviewSelection: true });
    expect(result[0].status).toBe(status);
    if (status === 'abstain') { expect(result[0]).not.toHaveProperty('selection'); expect(result[0]).toHaveProperty('reviewRequired', true); }
  }
  const reviewPost = vi.fn();
  expect((await candidatePipeline([source], false, { generate, post, reviewPost }))[0].status).toBe('selected');
  await candidatePipeline([source], true, { generate, post, reviewPost }, { reviewSelection: true });
  expect(reviewPost).not.toHaveBeenCalled();
  expect((await candidatePipeline([source], false, { generate, post, reviewPost: async () => { throw new Error('offline'); } }, { reviewSelection: true }))[0].status).toBe('error');
});
it('withholds a full-source agreement when sentence context changes the selected scope', async () => {
  const { requestId, candidates, ...source } = correctBound;
  let n = 0;
  const result = await candidatePipeline([source], false, {
    generate: async () => [{ caseId: source.caseId, candidates }],
    post: async () => JSON.stringify({ caseId: source.caseId, mentionId: source.target.mentionId, requestId, candidateId: 'all' }),
    reviewPost: async request => { const b = JSON.parse(request.messages[1].content); return JSON.stringify({ requestId: b.requestId, disposition: 'clear', candidateIds: [b.candidates[n++].candidateId] }); },
  }, { reviewSelection: true });
  expect(n).toBe(2); expect(result[0]).toMatchObject({ status: 'abstain', reasonCode: 'context_sensitive_scope_review', reviewRequired: true });
});
it('checks advice factual premises across all days without requiring that a proposed action already happened', async () => {
  const text = JSON.stringify({ ...output, recordedStatements: [], repeatedPatterns: [], ruminationNotice: '昨日は眠れなかったのですね。', nextAction: '少し休んでみてください。' });
  const prepared = prepareAdviceAudit(input, text);
  expect(prepared.requests.map(i => i.claim.field)).toEqual(['ruminationNotice', 'nextAction']);
  expect(new Set(prepared.requests[0].units.map(u => u.id)).size).toBe(prepared.requests[0].units.length);
  const report = await auditAdvice(input, text, true, async request => {
    const p = JSON.parse(request.messages[1].content);
    return JSON.stringify({ auditId: p.auditId, verdict: p.claim.field === 'nextAction' ? 'supported' : 'unsupported', evidenceIds: [] });
  });
  expect(report.status === 'reviewed' && report.groups.map(g => g.verdict)).toEqual(['unsupported', 'supported']);
});
it('requires the candidate CLI mode for scope review', async () => {
  await expect(runCli(['--review-selection'])).rejects.toThrow('--review-selection requires --select-modifiers');
});

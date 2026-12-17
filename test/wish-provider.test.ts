import { expect, it, vi } from 'vitest';
import { buildAdviceInput, buildAdviceDailyEvidence, createOllamaDailyExtractionProvider } from '../src/index.js';
import { maskSensitiveText } from '../src/safe-share.js';
import { groundedAdvice } from '../src/grounded-advice.js';
const response = (value: unknown) => new Response(JSON.stringify({ done: true, done_reason: 'stop', message: { content: typeof value === 'string' ? value : JSON.stringify(value) } }));
const log = { date: '2026-11-29', content: '道具を並べて、作業を始めたい。' };
const split = [{ quote: '道具を並べて', kind: 'action' }, { quote: '作業を始めたい。', kind: 'wish' }];
it('reviews a chain from the last pair until all steps share the wish and preserves original punctuation', async () => {
  const source = { ...log, content: '道具を並べて、机を拭いて、作業を始めたい。' };
  const calls: unknown[] = [];
  const fetchMock = vi.fn<typeof fetch>(async (_url, options) => {
    const request = JSON.parse(options!.body as string); calls.push(request);
    const data = JSON.parse(request.messages[1].content);
    return response(data.reviewId ? { reviewId: data.reviewId, decision: 'shared-wish' } : [{ quote: '道具を並べて', kind: 'action' }, { quote: '机を拭いて', kind: 'action' }, split[1]]);
  });
  const actual = await createOllamaDailyExtractionProvider('local-model', undefined, fetchMock)(source);
  expect(actual).toEqual(buildAdviceDailyEvidence(source, [{ quote: source.content, kind: 'wish' }]));
  expect(calls).toHaveLength(3);
});
it('retains a confirmed completed action and does not repeatedly review the same separate pair', async () => {
  const source = { ...log, content: '既に道具を並べ終えて、作業を始めたい。' };
  const extracted = [{ quote: '既に道具を並べ終えて', kind: 'action' }, split[1]];
  const fetchMock = vi.fn<typeof fetch>(async (_url, options) => {
    const data = JSON.parse(JSON.parse(options!.body as string).messages[1].content);
    return response(data.reviewId ? { reviewId: data.reviewId, decision: 'separate' } : extracted);
  });
  expect(await createOllamaDailyExtractionProvider('local-model', undefined, fetchMock)(source)).toEqual(buildAdviceDailyEvidence(source, extracted));
  expect(fetchMock).toHaveBeenCalledTimes(2);
});
it.each(['uncertain', 'wrong-id', 'invalid-json'])('fails closed on a %s scope response instead of returning the proposed action', async mode => {
  const fetchMock = vi.fn<typeof fetch>(async (_url, options) => {
    const data = JSON.parse(JSON.parse(options!.body as string).messages[1].content);
    return response(!data.reviewId ? split : mode === 'invalid-json' ? '{invalid' : { reviewId: mode === 'wrong-id' ? 'foreign' : data.reviewId, decision: mode === 'uncertain' ? 'uncertain' : 'shared-wish' });
  });
  await expect(createOllamaDailyExtractionProvider('local-model', undefined, fetchMock)(log)).rejects.toThrow();
});
it('uses the masked snapshot, configured model and endpoint for the extra call even if the caller mutates the log', async () => {
  const source = { ...log, content: 'user@example.com\n' + log.content }, original = source.content;
  const calls: { url: string; request: { model: string; think: boolean; messages: { content: string }[] } }[] = [];
  const fetchMock = vi.fn<typeof fetch>(async (url, options) => {
    const request = JSON.parse(options!.body as string), data = JSON.parse(request.messages[1].content); calls.push({ url: String(url), request });
    source.content = '後から変更した本文';
    return response(data.reviewId ? { reviewId: data.reviewId, decision: 'shared-wish' } : split);
  });
  const actual = await createOllamaDailyExtractionProvider('custom-model', 'http://127.0.0.1:11435/api/chat', fetchMock)(source, true);
  expect(actual[0].quote).toBe(log.content);
  expect(calls).toHaveLength(2);
  expect(calls[1].url).toBe('http://127.0.0.1:11435/api/chat'); expect(calls[1].request.model).toBe('custom-model'); expect(calls[1].request.think).toBe(false);
  expect(JSON.parse(calls[1].request.messages[1].content).source).toBe(maskSensitiveText(original));
  expect(JSON.stringify(calls)).not.toContain('user@example.com');
});
it('does not turn the reviewed shared wish into a repeated executed pattern across days', async () => {
  const logs = [{ ...log, date: '2026-11-28' }, log];
  const provider = createOllamaDailyExtractionProvider('local-model', undefined, async (_url, options) => {
    const data = JSON.parse(JSON.parse(options!.body as string).messages[1].content);
    return response(data.reviewId ? { reviewId: data.reviewId, decision: 'shared-wish' } : split);
  });
  const days = await Promise.all(logs.map(day => provider(day)));
  const output = groundedAdvice(buildAdviceInput(logs), days);
  expect(output.evidence.every(item => item.kind === 'wish')).toBe(true);
  expect(output.repeatedPatterns).toEqual([]);
});

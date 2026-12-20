import { expect, it, vi } from 'vitest';
import { createGroundedAdviceProvider, buildAdviceInput, createOllamaDailyExtractionProvider, buildAdviceDailyEvidence } from '../src/index.js';
import { readingKind, needsReadingReview } from '../src/reading-review.js';

const text = '「帰りたい」と書かれた付箋を読み直した。';
const reply = (value: unknown) => new Response(JSON.stringify({message: {content: JSON.stringify(value)}}));
const decision = (is_self: string, actor = '省略', completed = true) =>
  JSON.stringify({actor, is_self, completed});

it.each([
  [text, 'observation', 'implicit_self', 'action'],
  ['真木が『集合』という連絡を読んだ。', 'action', 'other', 'observation'],
] as const)('rechecks %s without exposing actor or masked text', async (content, kind, role, final) => {
  const log = {date: '2026-12-19', content};
  const mock = vi.fn<typeof fetch>()
    .mockResolvedValueOnce(reply([{quote:content, kind}]))
    .mockResolvedValueOnce(reply(JSON.parse(decision(role, role === 'other' ? '真木' : '省略'))));
  const result = await createOllamaDailyExtractionProvider(undefined, undefined, mock)(log);
  expect(result).toEqual(buildAdviceDailyEvidence(log, [{quote:content,kind:final}]));
  const calls = mock.mock.calls.map(([,init]) => JSON.parse(String(init?.body)));
  expect(calls).toHaveLength(2);
  for (const call of calls) expect(call).toMatchObject({model:'qwen3:14b-q4_K_M', options:{num_batch:512}});
  expect(calls[0].messages[0].content).toContain('入口は反対側です');
  expect(JSON.parse(calls[1].messages[1].content).対象).toBe(content.replace(/「.*」|『.*』/, '「文面」'));
});

it('retains the primary classification for unclear and masked actors unless guarded', () => {
  for (const kind of ['action','observation'] as const) {
    expect(readingKind(text,kind,decision('unclear'))).toBe(kind);
    expect(readingKind(text,kind,decision('self','「文 面」'))).toBe(kind);
  }
  expect(readingKind('兄が'+text,'action',decision('unclear'))).toBe('observation');
  expect(readingKind(text.slice(0,-1)+'らしい。','action',decision('self'))).toBe('observation');
  expect(readingKind(text,'action',decision('self','私',false))).toBe('observation');
  expect(readingKind(text,'observation',decision('self','私'))).toBe('action');
  expect(readingKind('「兄が来た」と書かれた札を読んだ。','observation',decision('implicit_self'))).toBe('action');
});

it('does not accept malformed actor decisions or include actor data in errors', () => {
  expect(() => readingKind(text,'action','bad')).toThrow('Invalid reading review JSON');
  expect(() => readingKind(text,'action',decision('bad','秘密'))).toThrow(/^Invalid reading review$/);
});
it('limits the trigger to reading with quotation or written text', () => {
  expect(needsReadingReview('赤く書かれた字を読みました。')).toBe(true);
  expect(needsReadingReview('新聞を読んだ。')).toBe(false);
  expect(needsReadingReview('「受付」を確認した。')).toBe(false);
});
it('honors explicit 9B calls and leaves wishes outside the gate', async () => {
  for (const [model,kind] of [['qwen3.5:9b','action'],[undefined,'wish']] as const) {
    const mock = vi.fn<typeof fetch>().mockResolvedValueOnce(reply([{quote:text,kind}]));
    await createOllamaDailyExtractionProvider(model,undefined,mock)({date:'2026-12-19',content:text});
    expect(mock).toHaveBeenCalledTimes(1);
    if (model) expect(JSON.parse(String(mock.mock.calls[0][1]?.body)).model).toBe(model);
  }
});

it.each(['other','invalid'])('keeps actor private in grounded advice for %s', async role => {
  const mock = vi.fn<typeof fetch>()
    .mockResolvedValueOnce(reply([{quote:text, kind:'action'}]))
    .mockResolvedValueOnce(reply({actor:'非公開テスト値',is_self:role,completed:true}));
  const input = buildAdviceInput([{date:'2026-12-19',content:text}]);
  const output = await createGroundedAdviceProvider(undefined,undefined,mock)(input);
  expect(output).not.toContain('非公開テスト値');
  const result = JSON.parse(output);
  expect(result.status).toBe(role === 'other' ? 'reviewed' : 'review-required');
  if (role === 'other') expect(result.evidence[0]).toMatchObject({quote:text,kind:'observation'});
  else expect(result.processingErrors[0].error).toContain('Invalid reading review');
});

it('rechecks quoted wish scope after promoting a reading observation', async () => {
  const quote = '明日「集合」を読んだ';
  const wish = 'あとで、返事を書きたい。';
  const mock = vi.fn<typeof fetch>()
    .mockResolvedValueOnce(reply([{quote,kind:'observation'}, {quote:wish,kind:'wish'}]))
    .mockResolvedValueOnce(reply(JSON.parse(decision('implicit_self'))));
  const extract = createOllamaDailyExtractionProvider(undefined, undefined, mock);
  await expect(extract({date:'2026-12-19',content:quote+wish})).rejects.toMatchObject({
    name:'DailyReviewRequiredError', issue:{reason:'quoted_scope'},
  });
  expect(mock).toHaveBeenCalledTimes(2);
});

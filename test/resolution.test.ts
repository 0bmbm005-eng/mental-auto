import { mkdtemp, mkdir, readFile, writeFile, readdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { afterEach, expect, it, vi } from 'vitest';
import { candidatePipeline } from '../src/candidate-pipeline.js';
import { focusSelection } from '../src/selection-context.js';
import { groundedAdvice } from '../src/grounded-advice.js';
import { readDailySources, syncMirrors } from '../src/mirrors.js';
import { recoverMobileTransaction } from '../src/mobile-transaction.js';
import { maskSensitiveText, validateMaskTerms } from '../src/safe-share.js';
import { buildAdviceInput, buildAdviceDailyEvidence, createGroundedAdviceProvider, runCli } from '../src/index.js';
const dirs: string[] = [];
async function base() { const p = await mkdtemp(join(tmpdir(), 'mental-resolution-')); dirs.push(p); await mkdir(join(p, 'logs')); return p; }
afterEach(async () => { await Promise.all(dirs.splice(0).map(p => rm(p, { recursive: true, force: true }))); });

it('reads identical mirror stats/advice, rejects stale or missing projections and resynchronizes', async () => {
  const p = await base(); const file = join(p, 'logs/2026-11-01.md'); await writeFile(file, '# 2026-11-01\n\n窓を拭いた。\n');
  await runCli(['--sync-mirrors', '--output-dir', p]);
  const plain = await runCli(['--stats', '--output-dir', p]);
  expect((await runCli(['--mirror-stats', '--output-dir', p])).stats).toEqual(plain.stats);
  expect((await runCli(['--mirror-advice', '--output-dir', p])).adviceContent).toBe((await runCli(['--advice', '--output-dir', p])).adviceContent);
  await writeFile(file, '# 2026-11-01\n\nChanged\n');
  await expect(readDailySources(p, true)).rejects.toThrow('Stale mirror');
  await syncMirrors(p); expect((await readDailySources(p, true))[0].content).toContain('Changed');
  await writeFile(join(p, 'logs/2026-11-02.md'), 'Second');
  await expect(readDailySources(p, true)).rejects.toThrow('Incomplete mirrors');
  await syncMirrors(p); await rm(file); await syncMirrors(p);
  expect((await readdir(join(p, 'mirror-logs'))).sort()).toEqual(['2026-11-02.json', 'manifest.json']);
});

it('recovers a log saved before history without duplicating an import', async () => {
  const p = await base(); const log = join(p, 'logs/2026-11-01.md');
  const inbox = join(p, 'inbox'); await mkdir(inbox); const source = join(inbox, '2026-11-01.md'); await writeFile(source, '追記');
  const { createHash } = await import('node:crypto');
  const history = JSON.stringify({ schemaVersion: 1, entries: [{ date: '2026-11-01', sha256: createHash('sha256').update('追記').digest('hex') }] });
  const afterLog = '# 2026-11-01\n\n## Mobile notes\n\n追記\n'; await writeFile(log, afterLog);
  await writeFile(join(p, 'logs/.mobile-import-pending.json'), JSON.stringify({ schemaVersion: 1, date: '2026-11-01', beforeLog: null, afterLog, beforeHistory: null, afterHistory: history }));
  await expect(runCli(['--import-mobile', source, '--output-dir', p, '--dry-run'])).rejects.toThrow('Pending mobile');
  expect((await runCli(['--import-mobile', source, '--output-dir', p])).mobileImportPlans?.[0].skipped).toBe(true);
  expect(await readFile(log, 'utf8')).toBe(afterLog);
});
it('refuses to overwrite edits made after an interrupted import', async () => {
  const p = await base(); const log = join(p, 'logs/2026-11-01.md'); await writeFile(log, 'User edit');
  await writeFile(join(p, 'logs/.mobile-import-pending.json'), JSON.stringify({ schemaVersion: 1, date: '2026-11-01', beforeLog: 'old', afterLog: 'new', beforeHistory: null, afterHistory: '{"schemaVersion":1,"entries":[]}' }));
  await expect(recoverMobileTransaction(p)).rejects.toThrow('conflicts');
  expect(await readFile(log, 'utf8')).toBe('User edit');
});

it('keeps abstention reasons and prevents sending review cases to the model', async () => {
  const { candidatePipeline } = await import('../src/candidate-pipeline.js');
  const input = { caseId: 'review', source: '調査し原因を調べた。', target: { mentionId: 'cause', coreQuote: '原因', start: 3, end: 5 } };
  const generate = vi.fn(async () => [{ caseId: 'review', candidates: [], reasonCode: 'continuative_before_object_requires_review', reviewRequired: true }]);
  const post = vi.fn();
  for (const preview of [true, false]) {
    const result = await candidatePipeline([input], preview, { generate, post });
    expect(result[0]).toMatchObject({ status: 'abstain', reasonCode: 'continuative_before_object_requires_review', reviewRequired: true });
    expect(result[0].bound?.source).toBe(input.source);
  }
  expect(post).not.toHaveBeenCalled();
});

it('rejects contradictory generation review metadata before any model call', async () => {
  const { candidatePipeline } = await import('../src/candidate-pipeline.js');
  const input = { caseId: 'r', source: '読んだ本', target: { mentionId: 'book', coreQuote: '本', start: 3, end: 4 } };
  const post = vi.fn();
  for (const output of [
    { caseId: 'r', candidates: [], reviewRequired: 'true' },
    { caseId: 'r', candidates: [], reviewRequired: true },
    { caseId: 'r', candidates: [], reasonCode: '' },
    { caseId: 'r', candidates: [{ candidateId: 'c', quote: '読んだ', start: 0, end: 3 }], reviewRequired: true, reasonCode: 'review' },
  ]) {
    await expect(candidatePipeline([input], false, { generate: async () => [output] as any, post })).rejects.toThrow('review metadata');
  }
  const valid = { caseId: 'r', candidates: [{ candidateId: 'c', quote: '読んだ', start: 0, end: 3 }] };
  const second = { ...input, caseId: 'second' };
  await expect(candidatePipeline([input, second], false, {
    generate: async () => [valid, { ...valid, caseId: 'second', reviewRequired: true, reasonCode: 'review' }], post,
  })).rejects.toThrow('review metadata');
  expect(post).not.toHaveBeenCalled();
});

it('rejects an accidental memo in grounded advice mode', async () => {
  await expect(runCli(['--advice', '--advice-provider', 'ollama', '--grounded-advice', 'accidental memo']))
    .rejects.toThrow('memo arguments');
});

it('uses the previous calendar month even on March 31', async () => {
  vi.useFakeTimers();
  try {
    vi.setSystemTime(new Date('2026-03-31T00:00:00Z'));
    const p = await base(); await writeFile(join(p, 'logs/2026-02-28.md'), 'February');
    const stats = (await runCli(['--stats', '--output-dir', p])).stats!;
    expect(stats.logDaysLastMonth).toBe(1); expect(stats.logRateLastMonth).toBeCloseTo(100 / 28);
  } finally { vi.useRealTimers(); }
});
it('imports nested folders, excludes archive, and rejects an empty batch before writes', async () => {
  const p = await base(); const inbox = join(p, 'inbox'); await mkdir(join(inbox, 'phone/archive'), { recursive: true });
  await writeFile(join(inbox, 'phone/2026-11-01.md'), 'note'); await writeFile(join(inbox, 'phone/archive/2026-10-01.md'), 'old');
  await writeFile(join(inbox, '2026-11-02.md'), ' \n');
  await expect(runCli(['--import-mobile', inbox, '--output-dir', p])).rejects.toThrow('Empty mobile');
  expect(await readdir(join(p, 'logs'))).toEqual([]);
  await rm(join(inbox, '2026-11-02.md'));
  expect((await runCli(['--import-mobile', inbox, '--output-dir', p])).mobileImportPlans).toHaveLength(1);
  expect(await readFile(join(inbox, 'phone/archive/2026-11-01.md'), 'utf8')).toBe('note');
});
it('refuses a concurrent import lock without changing the source', async () => {
  const p = await base(); const source = join(p, '2026-11-01.md'); await writeFile(source, 'note');
  await writeFile(join(p, 'logs/.mobile-import.lock'), '{}');
  await expect(runCli(['--import-mobile', source, '--output-dir', p])).rejects.toThrow('locked');
  expect(await readFile(source, 'utf8')).toBe('note');
});

it('masks explicitly supplied names literally and keeps Japanese prose after a path', async () => {
  expect(maskSensitiveText('山田(A)が /Users/kei/test、確認した。電話:090-1234-5678', ['山田(A)'])).toBe('[masked-term]が [masked-path]、確認した。電話:[masked-phone]');
  expect(maskSensitiveText('2026-11-29 and 090-1234-5678')).toBe('2026-11-29 and 090-1234-5678');
  expect(() => validateMaskTerms([''])).toThrow(); expect(() => validateMaskTerms(['a\nb'])).toThrow();
  const p = await base(), terms = join(p, 'terms.json'); await writeFile(terms, '["会社A"]');
  expect((await runCli(['--safe-share', '会社Aへ行った', '--mask-terms', terms])).safeShareText).toBe('[masked-term]へ行った');
});

it('grounded advice keeps wishes verbatim and only groups identical executed quotes across dates', async () => {
  const logs = [{ date: '2026-11-01', content: '窓を拭いた。\r\n外へ出たい。' }, { date: '2026-11-02', content: '窓を拭いた。\n外へ出たい。' }, { date: '2026-11-03', content: '外へ出たい。' }];
  const input = buildAdviceInput(logs); const days = logs.map(log => buildAdviceDailyEvidence(log, [{ quote: '外へ出たい。', kind: 'wish' }, ...(log.content.includes('窓') ? [{ quote: '窓を拭いた。', kind: 'action' }] : [])]));
  const out = groundedAdvice(input, days);
  expect(out.repeatedPatterns).toHaveLength(1); expect(out.repeatedPatterns[0]).toMatchObject({ summary: '窓を拭いた。', evidenceDates: ['2026-11-01', '2026-11-02'] });
  expect(out.recordedStatements.filter(s => s.statement === '外へ出たい。')).toHaveLength(3);
  expect(() => groundedAdvice(input, [days[1], days[0], days[2]])).toThrow('Unmatched');
  const fetchMock = vi.fn(async () => new Response(JSON.stringify({ message: { content: JSON.stringify([{ quote: '外へ出たい。', kind: 'wish' }]) } })));
  expect(JSON.parse(await createGroundedAdviceProvider('local', undefined, fetchMock)(input)).schemaVersion).toBe(2);
  expect(fetchMock).toHaveBeenCalledTimes(3);
});

it('grounded grouping distinguishes executed object words from wishes and plans', () => {
  const executed = ['たい焼きを買った。', '予定表を片付けた。', '旅行の予定を立てた。'];
  const excluded = ['棚を作りたい。', '棚を作りたかった。', '棚を作りたいと思った。', '棚を作るつもりだった。', '棚を作る予定です。', '棚を作る予定がある。', '棚を作りたかったが、材料がなかった。', '棚を作らなかった。', '昨日と同じ棚を作った。', '訂正、棚を作った。'];
  for (const quote of [...executed, ...excluded]) {
    const logs = ['2026-11-01', '2026-11-02'].map(date => ({ date, content: quote }));
    const days = logs.map(log => buildAdviceDailyEvidence(log, [{ quote, kind: 'action' }]));
    const result = groundedAdvice(buildAdviceInput(logs), days);
    expect(result.repeatedPatterns.length, quote).toBe(executed.includes(quote) ? 1 : 0);
    expect(result.evidence.map(item => item.quote)).toEqual([quote, quote]);
    const wishes = logs.map(log => buildAdviceDailyEvidence(log, [{ quote, kind: 'wish' }]));
    expect(groundedAdvice(buildAdviceInput(logs), wishes).repeatedPatterns).toEqual([]);
  }
});

it('pipeline validates all inputs before sending, restores original positions and isolates failures', async () => {
  const fixtures = JSON.parse(await readFile(new URL('./fixtures/candidate-selection/positioned.json', import.meta.url), 'utf8'));
  const inputs = fixtures.map(({ request }: any) => ({ caseId: request.caseId, source: request.source, target: request.target }));
  const generate = vi.fn(async () => fixtures.map(({ request }: any) => ({ caseId: request.caseId, candidates: request.candidates })));
  const post = vi.fn(async (request: any) => {
    const input = JSON.parse(request.messages[1].content);
    if (input.caseId !== 'selection') return fixtures.find((f: any) => f.request.caseId === input.caseId).content;
    const fixture = fixtures.find((f: any) => focusSelection(f.request).focused.requestId === input.requestId);
    const original = JSON.parse(fixture.content), rank = fixture.request.candidates.findIndex((c: any) => c.candidateId === original.candidateId);
    return JSON.stringify({ caseId: input.caseId, mentionId: input.target.mentionId, requestId: input.requestId, candidateId: input.candidates[rank].candidateId });
  });
  expect((await candidatePipeline(inputs, true, { generate, post })).every(r => r.status === 'preview')).toBe(true); expect(post).not.toHaveBeenCalled();
  const selected = await candidatePipeline(inputs, false, { generate, post });
  expect(selected.every(r => r.status === 'selected')).toBe(true);
  for (let i = 0; i < fixtures.length; i++) expect(selected[i].selection).toEqual(fixtures[i].expected);
  expect(post).toHaveBeenCalledTimes(12);
  post.mockClear(); await expect(candidatePipeline([...inputs, inputs[0]], false, { generate, post })).rejects.toThrow('Duplicate'); expect(post).not.toHaveBeenCalled();
  post.mockImplementationOnce(async () => 'bad'); const results = await candidatePipeline(inputs, false, { generate, post });
  expect(results[0].status).toBe('error'); expect(results.slice(1).every(r => r.status === 'selected')).toBe(true); expect(post).toHaveBeenCalledTimes(12);
  post.mockClear();
  const focused = await candidatePipeline(inputs, false, { generate, post }, { focusContext: true });
  for (let i = 0; i < fixtures.length; i++) {
    expect(focused[i].selection).toEqual(fixtures[i].expected);
    expect(focused[i].bound).toEqual(fixtures[i].request);
  }
  expect(post).toHaveBeenCalledTimes(12);
});

it('requires an explicit candidate mode for focused selection', async () => {
  await expect(runCli(['--focus-selection'])).rejects.toThrow('--focus-selection requires --select-modifiers');
  await expect(runCli(['--stats', '--focus-selection'])).rejects.toThrow('--focus-selection requires --select-modifiers');
});

import { expect, it, vi } from 'vitest';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { buildAdviceInput, createGroundedAdviceProvider, runCli } from '../src/index.js';
import { formatGroundedAdviceText, formatGroundedProgressLine, groundedAdvice, type GroundedProgressEvent } from '../src/grounded-advice.js';

const date = '2026-01-01';
const args = ['--advice', '--grounded-advice', '--advice-provider', 'ollama'];
const base = {
  ...groundedAdvice(buildAdviceInput([]), []),
  reviewRequired: false, reviewIssues: [], processingErrors: [], sourceCoverage: [],
};

it('renders verbatim patterns, evaluations and sorted daily quotes', () => {
  const logs = ['2026-01-02', date].map(date => ({ date, content: '歩いた。よくできた。' }));
  const result = groundedAdvice(buildAdviceInput(logs), logs.map(({ date }) => [
    { date, id: date + ':1', kind: 'action', quote: '歩いた。' },
    { date, id: date + ':2', kind: 'selfEvaluation', quote: 'よくできた。' },
  ]));
  const text = formatGroundedAdviceText({ ...base, ...result });
  for (const value of ['確認事項なし', '根拠引用：4件', 'action: 2', 'selfEvaluation: 2',
    '[2026-01-01, 2026-01-02] 歩いた。', '[2026-01-01] よくできた。', '[action] 歩いた。',
    result.nextAction, result.ruminationNotice, ...result.limitations]) expect(text).toContain(value);
  expect(text.indexOf('### ' + date)).toBeLessThan(text.indexOf('### 2026-01-02'));
  expect(text).not.toContain('## 要確認事項');
});

it('keeps all warnings and empty sections', () => {
  const text = formatGroundedAdviceText({ ...base, reviewRequired: true,
    sourceCoverage: [{ date, units: [{ gaps: [{}] }, { gaps: [{}] }], ambiguousQuotes: ['雨'] }],
    reviewIssues: [{ date, reason: 'scope_invalid_response', error: 'invalid' }],
    processingErrors: [{ date, error: 'failed' }],
  });
  for (const value of ['要確認あり', '## 日別の根拠引用\nなし', '[2026-01-01] 未引用箇所：2件、引用位置不明：1件',
    '  - 位置不明：雨', 'scope_invalid_response', '処理エラー：failed']) expect(text).toContain(value);
});

it('lists unquoted gap and ambiguous quote excerpts in text warnings up to 10 items per day', () => {
  const manyGaps = Array.from({ length: 12 }, (_, i) => ({ quote: `抜粋${i + 1}\n続き` }));
  const text = formatGroundedAdviceText({
    ...base,
    reviewRequired: true,
    sourceCoverage: [{ date, reviewRequired: true, units: [{ gaps: manyGaps }], ambiguousQuotes: ['歩いた。'] }],
  });
  expect(text).toContain('- [2026-01-01] 未引用箇所：12件、引用位置不明：1件');
  expect(text).toContain('  - 未引用：抜粋1 続き');
  expect(text).toContain('  - 未引用：抜粋10 続き');
  expect(text).not.toContain('  - 未引用：抜粋11');
  expect(text).toContain('  - ほか未引用 2件（詳細は --advice-format json を参照）');
  expect(text).toContain('  - 位置不明：歩いた。');
});

it.each([[], ['yaml'], ['--help']])('rejects invalid format %s', async value => {
  await expect(runCli([...args, '--advice-format', ...(value ? [value] : [])])).rejects.toThrow('--advice-format');
});
it.each(['--advice', '--grounded-advice', '--advice-provider'])('requires %s', async option => {
  const partial = option === '--advice-provider' ? args.slice(0, 2) : args.filter(arg => arg !== option);
  await expect(runCli([...partial, '--advice-format', 'json'])).rejects.toThrow('--advice-format');
});

it.each([0, 2, 1])('preserves exit %i in default JSON, explicit JSON and text', code => {
  const dir = mkdtempSync(join(tmpdir(), 'grounded-format-'));
  try {
    mkdirSync(join(dir, 'logs'));
    writeFileSync(join(dir, 'logs', date + '.md'), '歩いた。');
    const fixture = join(dir, 'fixture.mjs');
    const content = code === 1 ? 'invalid' : code === 2 ? '[]' : '[{"kind":"action","quote":"歩いた。"}]';
    writeFileSync(fixture, `globalThis.fetch = async () => Response.json({done:true,done_reason:"stop",message:{content:${JSON.stringify(content)}}});`);
    const outputs = ['', 'json', 'text'].map(format => {
      const result = spawnSync(process.execPath, ['--import', fixture, 'dist/index.js', ...args,
        '--output-dir', dir, ...(format ? ['--advice-format', format] : [])], { encoding: 'utf8' });
      expect(result.status, result.stderr + result.stdout).toBe(code);
      expect(result.stderr).toBe('');
      return result.stdout;
    });
    expect(outputs[0]).toEqual(outputs[1]);
    expect(JSON.parse(outputs[1]).schemaVersion).toBe(2);
    expect(outputs[2]).toContain('=== Grounded Advice (v2) ===');
    expect(outputs[2]).toContain(code === 0 ? '[action] 歩いた。' : code === 2 ? '要確認あり' : '処理エラー');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

it('formats anonymous day-level progress lines and emits events for empty, ok, and failed days', async () => {
  expect(formatGroundedProgressLine({ type: 'start', date: '2026-01-01', index: 1, total: 3 }))
    .toBe('[mental-auto] grounded-advice (1/3) 2026-01-01 抽出中...');
  expect(formatGroundedProgressLine({ type: 'skip-empty', date: '2026-01-02', index: 2, total: 3 }))
    .toBe('[mental-auto] grounded-advice (2/3) 2026-01-02 空メモのためスキップ');
  expect(formatGroundedProgressLine({ type: 'done', date: '2026-01-03', index: 3, total: 3, evidenceCount: 2, reviewRequired: false, error: false }))
    .toBe('[mental-auto] grounded-advice (3/3) 2026-01-03 完了（引用2件）');
  expect(formatGroundedProgressLine({ type: 'done', date: '2026-01-03', index: 3, total: 3, evidenceCount: 1, reviewRequired: true, error: false }))
    .toBe('[mental-auto] grounded-advice (3/3) 2026-01-03 完了（引用1件・要確認あり）');
  expect(formatGroundedProgressLine({ type: 'done', date: '2026-01-03', index: 3, total: 3, evidenceCount: 0, reviewRequired: false, error: true }))
    .toBe('[mental-auto] grounded-advice (3/3) 2026-01-03 完了（引用0件・エラーあり）');

  const events: GroundedProgressEvent[] = [];
  const post = vi.fn<typeof fetch>(async (_url, options) => {
    const data = JSON.parse(JSON.parse(options!.body as string).messages[1].content);
    if (data.content.includes('休んだ。')) return Response.json({ done: true, done_reason: 'stop', message: { content: '[]' } });
    if (data.content.includes('走った。')) throw new Error('offline');
    return Response.json({ done: true, done_reason: 'stop', message: { content: '[{"kind":"action","quote":"歩いた。"}]' } });
  });
  const input = buildAdviceInput([
    { date: '2026-01-01', content: '# 2026-01-01\n\n_No memo provided_\n' },
    { date: '2026-01-02', content: '# 2026-01-02\n\n歩いた。\n' },
    { date: '2026-01-03', content: '# 2026-01-03\n\n休んだ。\n' },
    { date: '2026-01-04', content: '# 2026-01-04\n\n走った。\n' },
  ]);
  await createGroundedAdviceProvider('local', undefined, post, false, event => events.push(event))(input);
  expect(post).toHaveBeenCalledTimes(3);
  expect(events).toEqual([
    { type: 'skip-empty', date: '2026-01-01', index: 1, total: 4 },
    { type: 'start', date: '2026-01-02', index: 2, total: 4 },
    { type: 'done', date: '2026-01-02', index: 2, total: 4, evidenceCount: 1, reviewRequired: false, error: false },
    { type: 'start', date: '2026-01-03', index: 3, total: 4 },
    { type: 'done', date: '2026-01-03', index: 3, total: 4, evidenceCount: 0, reviewRequired: true, error: false },
    { type: 'start', date: '2026-01-04', index: 4, total: 4 },
    { type: 'done', date: '2026-01-04', index: 4, total: 4, evidenceCount: 0, reviewRequired: true, error: true },
  ]);
});

it('limits recent logs with --advice-days for advice, mirror-advice, and preview', async () => {
  const dir = mkdtempSync(join(tmpdir(), 'advice-days-'));
  try {
    mkdirSync(join(dir, 'logs'));
    for (const d of ['2026-01-01', '2026-01-02', '2026-01-03', '2026-01-04']) {
      writeFileSync(join(dir, 'logs', d + '.md'), `# ${d}\n\nメモ ${d}\n`);
    }
    const oneDay = await runCli(['--output-dir', dir, '--advice', '--advice-days', '1']);
    expect(oneDay.adviceContent).toContain('# 2026-01-04');
    expect(oneDay.adviceContent).not.toContain('# 2026-01-03');
    expect(oneDay.adviceContent).toContain('- このログの中で、気づいたことや変化はありますか？');

    const fourDays = await runCli(['--output-dir', dir, '--advice', '--advice-days', '5']);
    expect(fourDays.adviceContent).toContain('# 2026-01-01');
    expect(fourDays.adviceContent).toContain('# 2026-01-04');
    expect(fourDays.adviceContent).toContain('- この4件のログの間で、何が変化しましたか？');

    const previewOne = await runCli(['--output-dir', dir, '--advice', '--advice-days', '1', '--advice-provider', 'ollama', '--preview-advice']);
    expect(previewOne.advicePreviewContent).toContain('2026-01-04');
    expect(previewOne.advicePreviewContent).not.toContain('2026-01-03');
    expect(previewOne.advicePreviewContent).toContain('このログの中で、気づいたことや変化はありますか？');

    await runCli(['--output-dir', dir, '--sync-mirrors']);
    const mirrorTwo = await runCli(['--output-dir', dir, '--mirror-advice', '--advice-days', '2']);
    expect(mirrorTwo.adviceContent).toContain('# 2026-01-03');
    expect(mirrorTwo.adviceContent).toContain('# 2026-01-04');
    expect(mirrorTwo.adviceContent).not.toContain('# 2026-01-02');
    expect(mirrorTwo.adviceContent).toContain('- この2件のログの間で、何が変化しましたか？');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

it.each([undefined, '0', '-1', '31', '1.5', 'abc', '--help'])('rejects invalid --advice-days %j', async value => {
  await expect(runCli(['--advice', '--advice-days', ...(value !== undefined ? [value] : [])])).rejects.toThrow('--advice-days');
});

it('rejects duplicate or standalone --advice-days', async () => {
  await expect(runCli(['--advice', '--advice-days', '1', '--advice-days', '2'])).rejects.toThrow('Duplicate --advice-days');
  await expect(runCli(['--advice-days', '2'])).rejects.toThrow('--advice-days requires --advice or --mirror-advice');
  await expect(runCli(['--stats', '--advice-days', '2'])).rejects.toThrow('--advice-days requires --advice or --mirror-advice');
});

it('writes --advice-output as a new 0600 file and refuses existing files or missing parents before model calls', async () => {
  const { readFileSync, statSync } = await import('node:fs');
  const dir = mkdtempSync(join(tmpdir(), 'advice-output-'));
  try {
    mkdirSync(join(dir, 'logs'));
    writeFileSync(join(dir, 'logs', '2026-01-01.md'), '# 2026-01-01\n\n歩いた。\n');
    const outFile = join(dir, 'advice.txt');
    const result = await runCli(['--output-dir', dir, '--advice', '--advice-days', '1', '--advice-output', outFile]);
    expect(readFileSync(outFile, 'utf8')).toBe(result.adviceContent + '\n');
    if (process.platform !== 'win32') expect(statSync(outFile).mode & 0o777).toBe(0o600);

    const provider = vi.fn();
    await expect(runCli(['--output-dir', dir, '--advice', '--advice-provider', 'ollama', '--advice-output', outFile], { adviceProvider: provider }))
      .rejects.toThrow('already exists');
    expect(provider).not.toHaveBeenCalled();

    await expect(runCli(['--output-dir', dir, '--advice', '--advice-output', join(dir, 'missing', 'out.txt')]))
      .rejects.toThrow('Parent directory does not exist');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

it('rejects invalid, duplicate, standalone, or preview-combined --advice-output', async () => {
  await expect(runCli(['--advice', '--advice-output'])).rejects.toThrow('Missing value for --advice-output');
  await expect(runCli(['--advice', '--advice-output', '--stats'])).rejects.toThrow('Missing value for --advice-output');
  await expect(runCli(['--advice', '--advice-output', 'a.txt', '--advice-output', 'b.txt'])).rejects.toThrow('Duplicate --advice-output');
  await expect(runCli(['--advice-output', 'a.txt'])).rejects.toThrow('--advice-output requires --advice or --mirror-advice');
  await expect(runCli(['--advice', '--advice-provider', 'ollama', '--preview-advice', '--advice-output', 'a.txt']))
    .rejects.toThrow('--advice-output cannot be combined with --preview-advice');
});

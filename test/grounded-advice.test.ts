import { expect, it } from 'vitest';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { buildAdviceInput, runCli } from '../src/index.js';
import { formatGroundedAdviceText, groundedAdvice } from '../src/grounded-advice.js';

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
    'scope_invalid_response', '処理エラー：failed']) expect(text).toContain(value);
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
      return result.stdout;
    });
    expect(outputs[0]).toEqual(outputs[1]);
    expect(JSON.parse(outputs[1]).schemaVersion).toBe(2);
    expect(outputs[2]).toContain('=== Grounded Advice (v2) ===');
    expect(outputs[2]).toContain(code === 0 ? '[action] 歩いた。' : code === 2 ? '要確認あり' : '処理エラー');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

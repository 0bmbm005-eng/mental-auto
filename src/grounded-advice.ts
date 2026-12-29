import type { AdviceDailyEvidence, AdviceInput, AdviceLogInput } from './index.js';
import { evidenceSourceCoverage, isLogHeading } from './evidence-boundaries.js';

export function isEmptyMemoPlaceholder(quote: string): boolean {
  return quote.replace(/\r?\n$/u, '') === '_No memo provided_';
}

export function isNonContentLogLine(quote: string): boolean {
  return isLogHeading(quote) || isEmptyMemoPlaceholder(quote);
}

export function isLeadingBulletGap(
  unit: { start: number; end: number },
  gap: { quote: string; start: number; end: number },
): boolean {
  return gap.start === unit.start && gap.end < unit.end && /^\s*(?:[・•]\s*|[-*+]\s+)$/u.test(gap.quote);
}

/** Exclude generated empty-memo placeholder lines and leading bullet-only gaps from grounded-advice literal coverage. */
export function groundedSourceCoverage(log: AdviceLogInput, evidence: AdviceDailyEvidence[]) {
  const coverage = evidenceSourceCoverage(log, evidence);
  const units = coverage.units
    .filter(u => !isEmptyMemoPlaceholder(u.quote))
    .map(u => ({ ...u, gaps: u.gaps.filter(g => !isLeadingBulletGap(u, g)) }));
  return {
    ...coverage,
    units,
    reviewRequired: units.some(u => u.gaps.length) || coverage.ambiguousQuotes.length > 0,
  };
}

/** Verbatim evidence output: classification remains a model judgment, not verified fact. */
export function groundedAdvice(input: AdviceInput, days: AdviceDailyEvidence[][]) {
  if (days.length !== input.logs.length) throw new Error('Missing evidence day');
  const ids = new Set<string>();
  const evidence = days.flatMap((items, i) => items.map(item => {
    if (!['action', 'wish', 'inference', 'selfEvaluation', 'observation'].includes(item.kind) ||
        item.date !== input.logs[i].date || !input.logs[i].content.includes(item.quote) ||
        !item.quote.trim() || ids.has(item.id)) throw new Error('Unmatched grounded evidence');
    ids.add(item.id); return { ...item };
  }));
  const groups = new Map<string, AdviceDailyEvidence[]>();
  for (const item of evidence) {
    // Never generalize a wish, inference, or time-dependent reference into an executed pattern.
    // Require an expression boundary: object words such as たい焼き and 予定表
    // and the executed act 予定を立てた must not be mistaken for future execution.
    const wishOrPlan = /(?:たい|たかった)(?=と|です|が|けど|ので|から|のに|[、。！？!?]|\s*$)|(?:つもり|予定)(?=だ|で|が|は|に|と|[、。！？!?]|\s*$)/u.test(item.quote);
    if (item.kind !== 'action' || wishOrPlan || /かもしれ|なかった|ません|ない|同じ|それ|あれ|訂正|ではなく|じゃなく/.test(item.quote)) continue;
    const items = groups.get(item.quote) ?? []; items.push(item); groups.set(item.quote, items);
  }
  const repeatedPatterns = [...groups.entries()].flatMap(([quote, items]) => {
    const evidenceDates = [...new Set(items.map(item => item.date))].sort();
    return evidenceDates.length >= 2 ? [{ summary: quote, evidenceDates, evidenceIds: items.map(item => item.id) }] : [];
  });
  return {
    schemaVersion: 2, method: 'verbatim-daily-evidence', sanitized: input.sanitized,
    evidence,
    recordedStatements: evidence.map(item => ({ date: item.date, statement: item.quote, evidenceId: item.id })),
    selfEvaluations: evidence.filter(item => item.kind === 'selfEvaluation').map(item => ({ date: item.date, statement: item.quote, evidenceId: item.id })),
    repeatedPatterns,
    ruminationNotice: '記録だけで反芻の有無は判断しません。今は振り返りを終えて休んでもかまいません。',
    nextAction: '短い休憩を一つ取り、記録からいったん離れてください。',
    limitations: ['引用の原文一致と日付・IDを検証済み。意味分類・網羅性は未保証。',
      '繰り返しは複数日の完全一致引用に限定。言い換えや参照先は推測せず、取りこぼす場合がある。'],
  };
}

export type GroundedReport = ReturnType<typeof groundedAdvice> & {
  status: 'review-required' | 'reviewed';
  reviewRequired: boolean;
  reviewIssues: import('./daily-review-required.js').DailyReviewRequiredError['issue'][];
  processingErrors: { date: string; error: string }[];
  sourceCoverage: ReturnType<typeof import('./evidence-boundaries.js').evidenceSourceCoverage>[];
};

/** Display the verified provider payload without reinterpreting its claims. */
export function formatGroundedAdviceText(output: Record<string, unknown>): string {
  const report = output as GroundedReport;
  const kinds = ['action', 'observation', 'wish', 'inference', 'selfEvaluation'] as const;
  const days = new Map<string, string[]>();
  for (const { date, kind, quote } of report.evidence) {
    if (!days.has(date)) days.set(date, []);
    days.get(date)!.push(`- [${kind}] ${quote}`);
  }
  const lines = [
    '=== Grounded Advice (v2) ===',
    report.reviewRequired ? '要確認あり' : '確認事項なし',
    `根拠引用：${report.evidence.length}件`,
    kinds.map(kind => `${kind}: ${report.evidence.filter(item => item.kind === kind).length}`).join(' / '),
  ];
  function section(title: string, rows: string[]) {
    lines.push('', '## ' + title, ...(rows.length ? rows : ['なし']));
  }
  section('振り返り・次の一歩', [report.ruminationNotice, report.nextAction]);
  section('繰り返しパターン', report.repeatedPatterns.map(p => `- [${p.evidenceDates.join(', ')}] ${p.summary}`));
  section('自己評価', report.selfEvaluations.map(s => `- [${s.date}] ${s.statement}`));
  section('日別の根拠引用', [...days.keys()].sort().flatMap(date => ['### ' + date, ...days.get(date)!]));

  const maxDetailItems = 10;
  const warnings: string[] = [];
  for (const day of report.sourceCoverage) {
    const gapQuotes = day.units
      .flatMap(unit => unit.gaps.map(gap => typeof gap?.quote === 'string' ? gap.quote.replace(/\r?\n/gu, ' ').trim() : ''))
      .filter(Boolean);
    const gaps = day.units.reduce((sum, unit) => sum + unit.gaps.length, 0);
    if (day.reviewRequired || gaps || day.ambiguousQuotes.length) {
      warnings.push(`- [${day.date}] 未引用箇所：${gaps}件、引用位置不明：${day.ambiguousQuotes.length}件`);
      for (const quote of gapQuotes.slice(0, maxDetailItems)) warnings.push(`  - 未引用：${quote}`);
      if (gapQuotes.length > maxDetailItems) warnings.push(`  - ほか未引用 ${gapQuotes.length - maxDetailItems}件（詳細は --advice-format json を参照）`);
      for (const quote of day.ambiguousQuotes.slice(0, maxDetailItems)) {
        const line = quote.replace(/\r?\n/gu, ' ').trim();
        if (line) warnings.push(`  - 位置不明：${line}`);
      }
      if (day.ambiguousQuotes.length > maxDetailItems) warnings.push(`  - ほか位置不明 ${day.ambiguousQuotes.length - maxDetailItems}件（詳細は --advice-format json を参照）`);
    }
  }
  for (const issue of report.reviewIssues) warnings.push(`- [${issue.date}] ${issue.reason}：${issue.error}`);
  for (const item of report.processingErrors) warnings.push(`- [${item.date}] 処理エラー：${item.error}`);
  if (report.reviewRequired || warnings.length) section('要確認事項', warnings.length ? warnings : ['要確認あり']);
  section('注意事項', report.limitations.map(item => '- ' + item));
  return lines.join('\n');
}

export type GroundedProgressEvent =
  | { type: 'start'; date: string; index: number; total: number }
  | { type: 'skip-empty'; date: string; index: number; total: number }
  | { type: 'done'; date: string; index: number; total: number; evidenceCount: number; reviewRequired: boolean; error: boolean };

/** Format anonymous day-level progress for interactive stderr display. */
export function formatGroundedProgressLine(event: GroundedProgressEvent): string {
  const prefix = `[mental-auto] grounded-advice (${event.index}/${event.total}) ${event.date}`;
  if (event.type === 'start') return `${prefix} 抽出中...`;
  if (event.type === 'skip-empty') return `${prefix} 空メモのためスキップ`;
  const suffix = event.error ? '・エラーあり' : event.reviewRequired ? '・要確認あり' : '';
  return `${prefix} 完了（引用${event.evidenceCount}件${suffix}）`;
}

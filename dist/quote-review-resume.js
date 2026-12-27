import { readFile } from 'node:fs/promises';
function object(value) {
    return value !== null && typeof value === 'object' && !Array.isArray(value);
}
/** Read-only view of a CLI report. Never approves or changes a selection. */
export async function resumeQuoteReview(file) {
    let report;
    try {
        report = JSON.parse(await readFile(file, 'utf8'));
    }
    catch {
        throw new Error('確認JSONを読み込めません（ファイルまたはJSONを確認してください）');
    }
    if (!object(report))
        throw new Error('確認JSONはオブジェクトである必要があります');
    if (report.kind === 'quote-review-preview' || report.simulated === true)
        throw new Error('試用記録はCLIの再開入力には使えません');
    const fail = () => { throw new Error('Invalid quote review report'); };
    if (report.schemaVersion !== 1 || !['preview', 'executed'].includes(report.mode) ||
        typeof report.partialQuoteIntended !== 'boolean' || !Array.isArray(report.partialQuoteCases) ||
        report.partialQuoteCases.some((id) => typeof id !== 'string') ||
        new Set(report.partialQuoteCases).size !== report.partialQuoteCases.length ||
        !Array.isArray(report.sources) || !Array.isArray(report.results))
        fail();
    const sources = new Map();
    for (const source of report.sources) {
        if (!object(source) || typeof source.caseId !== 'string' || typeof source.source !== 'string' || sources.has(source.caseId))
            fail();
        sources.set(source.caseId, source.source);
    }
    if (report.partialQuoteCases.some((id) => !sources.has(id)))
        fail();
    const seen = new Set();
    for (const row of report.results) {
        if (!object(row) || typeof row.caseId !== 'string' || !sources.has(row.caseId) || seen.has(row.caseId) ||
            !['selected', 'abstain', 'preview', 'error'].includes(row.status) ||
            (row.reviewRequired !== undefined && typeof row.reviewRequired !== 'boolean') ||
            (row.partialQuoteIntended !== undefined && typeof row.partialQuoteIntended !== 'boolean') ||
            (row.reasonCode !== undefined && row.reasonCode !== null && typeof row.reasonCode !== 'string'))
            fail();
        seen.add(row.caseId);
    }
    const rows = report.results;
    const count = (predicate) => rows.filter(predicate).length;
    return {
        schemaVersion: 1, kind: 'quote-review-resume', mode: report.mode,
        note: 'Resumed view only. Original report is unchanged; no selection is automatically corrected or approved.',
        partialQuoteIntended: report.partialQuoteIntended, partialQuoteCases: report.partialQuoteCases,
        summary: { total: rows.length, selected: count(r => r.status === 'selected'),
            pendingReview: count(r => r.reviewRequired === true), preview: count(r => r.status === 'preview'),
            abstainWithoutReview: count(r => r.status === 'abstain' && r.reviewRequired !== true),
            error: count(r => r.status === 'error'), partialQuoteIntended: count(r => r.partialQuoteIntended === true) },
        pendingCases: rows.filter(r => r.reviewRequired === true || r.status === 'preview').map(r => ({
            caseId: r.caseId, status: r.status, reviewRequired: r.reviewRequired === true,
            reasonCode: r.reasonCode ?? null, partialQuoteIntended: r.partialQuoteIntended === true,
            source: sources.get(r.caseId),
            ...(r.proposedSelection !== undefined ? { proposedSelection: r.proposedSelection } : {}),
            ...(r.issues !== undefined ? { issues: r.issues } : {}),
            ...(r.confirmationCandidates !== undefined ? { confirmationCandidates: r.confirmationCandidates } : {}),
        })),
    };
}

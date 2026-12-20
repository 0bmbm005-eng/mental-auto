import { createHash } from 'node:crypto';
import { validateAnnotationReview } from './annotation-review.js';
import { scoreAnnotationSelections } from './annotation-score.js';
const hash = (text) => createHash('sha256').update(text).digest('hex');
const marker = '[フォーム自動記録: r1-question-v2／後ろの苗・育てた場所の手がかり]';
const signature = (item) => JSON.stringify([item.decision, item.spans.map(s => [s.start, s.end]).sort((a, b) => a[0] - b[0] || a[1] - b[1])]);
/** Collection-aware evaluation. Never infer a question version from its answer or date. */
export function evaluateCollection(packetText, value, outputs) {
    const packet = JSON.parse(packetText), data = value;
    if (!data || data.schemaVersion !== 1 || data.sourceSha256 !== hash(packetText) || !Array.isArray(data.responses))
        throw Error('Invalid collection or source hash');
    const seen = new Set();
    const records = data.responses.map((row, index) => {
        if (!row || typeof row.responseId !== 'string' || !row.responseId || seen.has(row.responseId) || !Array.isArray(row.completedCaseIds) || !row.evaluation || typeof row.evaluation.excluded !== 'boolean' || !(row.evaluation.reason === null || typeof row.evaluation.reason === 'string'))
            throw Error('Invalid collection record or exclusion metadata');
        seen.add(row.responseId);
        validateAnnotationReview(packetText, row.review);
        if (new Set(row.completedCaseIds).size !== row.completedCaseIds.length || row.completedCaseIds.length !== row.review.items.length || row.completedCaseIds.some(id => !row.review.items.some(item => item.caseId === id)))
            throw Error('Completed IDs differ from saved answers');
        if (row.evaluation.excluded && !row.evaluation.reason?.trim())
            throw Error('Missing exclusion reason');
        const testLabel = /^テスト(?:$|[\s　])/u.test(row.review.annotator.id.trim());
        const excluded = row.evaluation.excluded || testLabel;
        const r1 = row.review.items.find(item => item.caseId === 'r1');
        const version = !r1 ? 'missing' : r1.note.split('\n').includes(marker) ? 'location-v2' : 'unknown';
        return { record: index + 1, row, excluded, reason: row.evaluation.excluded ? row.evaluation.reason : testLabel ? 'Explicit test label' : null, version };
    });
    const eligible = records.filter(r => !r.excluded);
    const cases = packet.cases.map(input => {
        const groups = input.caseId === 'r1' ? ['location-v2', 'unknown'] : ['unchanged'];
        return { caseId: input.caseId, groups: groups.map(condition => {
                const answers = eligible.filter(r => input.caseId !== 'r1' || r.version === condition).flatMap(r => {
                    const item = r.row.review.items.find(i => i.caseId === input.caseId);
                    return item ? [{ record: r.record, item }] : [];
                });
                const comparable = condition !== 'unknown' ? answers.filter(a => a.item.decision !== 'unresolved') : [];
                const pairs = [];
                for (let i = 0; i < comparable.length; i++)
                    for (let j = i + 1; j < comparable.length; j++)
                        pairs.push({ records: [comparable[i].record, comparable[j].record], match: signature(comparable[i].item) === signature(comparable[j].item) });
                return { condition, answered: answers.length, unresolved: answers.filter(a => a.item.decision === 'unresolved').length, comparable: comparable.length, pairs, matchedPairs: pairs.filter(p => p.match).length };
            }) };
    });
    // Model outputs use the original modifier task, so newer/unknown r1 answers never enter its denominator.
    const model = outputs === undefined ? null : eligible.map(r => {
        const raw = scoreAnnotationSelections(packetText, r.row.review, outputs);
        const comparable = raw.cases.filter(c => c.caseId !== 'r1' && c.determinate);
        return { record: r.record, determinate: comparable.length, matched: comparable.filter(c => c.outcome === 'match').length,
            cases: raw.cases.filter(c => c.caseId !== 'r1'), r1: { condition: r.version, outcome: 'unscored-question-condition' } };
    });
    return { schemaVersion: 1, sourceSha256: hash(packetText), collectionSha256: hash(JSON.stringify(value)),
        summary: { records: records.length, excluded: records.length - eligible.length, eligible: eligible.length, answers: eligible.reduce((n, r) => n + r.row.completedCaseIds.length, 0), finished: eligible.filter(r => r.row.completedCaseIds.length === packet.cases.length).length },
        records: records.map(r => ({ record: r.record, excluded: r.excluded, reason: r.reason, r1Condition: r.version })), cases, model,
        note: 'Question versions and exclusions are evaluation conditions, not correctness labels. Unknown r1 versions are unscored. No independence or semantic accuracy is established.' };
}

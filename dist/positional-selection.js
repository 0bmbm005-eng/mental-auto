/** Positional protocol shared by candidate CLI and offline response verification. */
import { createHash } from 'node:crypto';
function keys(value, expected) {
    return typeof value === 'object' && value !== null && !Array.isArray(value) &&
        Object.keys(value).sort().join(',') === [...expected].sort().join(',');
}
const nonempty = (value) => typeof value === 'string' && value.length > 0;
function span(source, quote, start, end) {
    return nonempty(quote) && Number.isInteger(start) && Number.isInteger(end) &&
        0 <= start && start < end && end <= Array.from(source).length &&
        Array.from(source).slice(start, end).join('') === quote;
}
function validate(input) {
    if (!keys(input, ['caseId', 'source', 'target', 'candidates']) ||
        !nonempty(input.caseId) || typeof input.source !== 'string' ||
        !keys(input.target, ['mentionId', 'coreQuote', 'start', 'end']) ||
        !nonempty(input.target.mentionId) || !span(input.source, input.target.coreQuote, input.target.start, input.target.end) ||
        !Array.isArray(input.candidates) || input.candidates.length > 8)
        throw new Error('Invalid positional input');
    const ids = new Set();
    let previous;
    for (const candidate of input.candidates) {
        if (!keys(candidate, ['candidateId', 'quote', 'start', 'end']) ||
            !nonempty(candidate.candidateId) || ids.has(candidate.candidateId) ||
            !span(input.source, candidate.quote, candidate.start, candidate.end) || candidate.end > input.target.start ||
            (previous && (candidate.start < previous.start ||
                (candidate.start === previous.start && candidate.end <= previous.end))))
            throw new Error('Invalid positioned candidate');
        ids.add(candidate.candidateId);
        previous = candidate;
    }
}
// Match the Python position-id-v2 canonical object encoding (all protocol keys are ASCII).
function canonical(value) {
    if (Array.isArray(value))
        return '[' + value.map(canonical).join(',') + ']';
    if (typeof value === 'object' && value !== null)
        return '{' + Object.entries(value).sort(([a], [b]) => a < b ? -1 : a > b ? 1 : 0)
            .map(([key, item]) => JSON.stringify(key) + ':' + canonical(item)).join(',') + '}';
    return JSON.stringify(value);
}
function identity(input) {
    validate(input);
    return createHash('sha256').update(canonical({ protocol: 'position-id-v2', payload: input })).digest('hex');
}
export function bindPositionedSelection(input) {
    return { ...structuredClone(input), requestId: identity(input) };
}
function validateBound(request) {
    if (!keys(request, ['caseId', 'source', 'target', 'candidates', 'requestId']))
        throw new Error('Invalid bound input');
    const { requestId, ...input } = request;
    if (requestId !== identity(input))
        throw new Error('Request payload changed after binding');
    return input;
}
export function positionedSelectionSchema(request) {
    const input = validateBound(request);
    if (!input.candidates.length)
        throw new Error('Abstention has no selection request');
    return { type: 'object', properties: {
            caseId: { type: 'string', enum: [input.caseId] },
            mentionId: { type: 'string', enum: [input.target.mentionId] },
            candidateId: { type: 'string', enum: input.candidates.map(c => c.candidateId) },
            requestId: { type: 'string', enum: [request.requestId] },
        }, required: ['caseId', 'mentionId', 'candidateId', 'requestId'], additionalProperties: false };
}
export function parsePositionedSelection(request, content) {
    const input = validateBound(request);
    const result = JSON.parse(content);
    if (!keys(result, ['caseId', 'mentionId', 'candidateId', 'requestId']) ||
        result.caseId !== input.caseId || result.mentionId !== input.target.mentionId ||
        result.requestId !== request.requestId)
        throw new Error('Wrong selection identity');
    // The response is a flat object of strings. Inspect JSON string tokens after
    // parsing so escaped keys are counted too; JSON.parse alone keeps the last duplicate.
    if (![result.caseId, result.mentionId, result.candidateId, result.requestId].every(v => typeof v === 'string'))
        throw new Error('Invalid selection value');
    const names = new Set();
    for (const token of content.matchAll(/"(?:\\.|[^"\\])*"/g)) {
        if (!content.slice(token.index + token[0].length).trimStart().startsWith(':'))
            continue;
        const name = JSON.parse(token[0]);
        if (names.has(name))
            throw new Error('Duplicate JSON key');
        names.add(name);
    }
    const rank = input.candidates.findIndex(c => c.candidateId === result.candidateId);
    if (rank < 0)
        throw new Error('Unknown candidate ID');
    const candidate = input.candidates[rank];
    return { caseId: input.caseId, mentionId: input.target.mentionId, requestId: request.requestId,
        candidateId: candidate.candidateId, selectedQuote: candidate.quote,
        start: candidate.start, end: candidate.end, rank: rank + 1 };
}

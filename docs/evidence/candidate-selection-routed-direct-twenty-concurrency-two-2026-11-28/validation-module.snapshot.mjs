function occurrences(text, part) {
    const chars = Array.from(text), needle = Array.from(part);
    const positions = [];
    for (let i = 0; i <= chars.length - needle.length; i++) {
        if (chars.slice(i, i + needle.length).join('') === part)
            positions.push(i);
    }
    return positions;
}
export function validateSelectionInput(request) {
    const users = request.messages.filter(m => m.role === 'user');
    if (users.length !== 1)
        throw new Error('Expected one user message');
    const input = JSON.parse(users[0].content);
    if (!input || typeof input.sourceId !== 'string' || !input.sourceId ||
        typeof input.quote !== 'string' || typeof input.selectionTargetId !== 'string' ||
        !Array.isArray(input.nounMentions) || !Array.isArray(input.candidateQuotes) ||
        !input.candidateQuotes.length)
        throw new Error('Invalid selection input');
    const chars = Array.from(input.quote);
    const ids = new Set();
    for (const m of input.nounMentions) {
        if (!m || typeof m.mentionId !== 'string' || !m.mentionId || ids.has(m.mentionId) ||
            typeof m.coreQuote !== 'string' || !m.coreQuote ||
            !Number.isInteger(m.start) || !Number.isInteger(m.end) || m.start < 0 ||
            m.end <= m.start || m.end > chars.length ||
            chars.slice(m.start, m.end).join('') !== m.coreQuote)
            throw new Error('Invalid noun span or ID');
        ids.add(m.mentionId);
    }
    if (!ids.has(input.selectionTargetId))
        throw new Error('Unknown target ID');
    const candidates = new Set();
    for (const q of input.candidateQuotes) {
        if (typeof q !== 'string' || !q || candidates.has(q) || occurrences(input.quote, q).length !== 1)
            throw new Error('Candidate must have one unambiguous source occurrence');
        candidates.add(q);
    }
    return input;
}
export function parseSelection(request, content) {
    const input = validateSelectionInput(request);
    const value = JSON.parse(content);
    if (!value || typeof value !== 'object' || Array.isArray(value) ||
        Object.keys(value).length !== 2 || value.mentionId !== input.selectionTargetId ||
        typeof value.selectedQuote !== 'string' || !input.candidateQuotes.includes(value.selectedQuote))
        throw new Error('Invalid selection response');
    const start = occurrences(input.quote, value.selectedQuote)[0];
    return { mentionId: value.mentionId, selectedQuote: value.selectedQuote, start,
        end: start + Array.from(value.selectedQuote).length,
        rank: input.candidateQuotes.indexOf(value.selectedQuote) + 1 };
}
/** Pair barrier matches the measured protocol; failures never trigger retries. */
export async function selectCandidates(requests, concurrency, post) {
    if (concurrency !== 1 && concurrency !== 2)
        throw new Error('Concurrency must be 1 or 2');
    const inputs = requests.map(validateSelectionInput);
    if (new Set(inputs.map(i => i.sourceId)).size !== inputs.length)
        throw new Error('Duplicate case ID');
    const results = [];
    for (let offset = 0; offset < requests.length; offset += concurrency) {
        const group = await Promise.all(requests.slice(offset, offset + concurrency).map(async (request, i) => {
            const caseId = inputs[offset + i].sourceId;
            try {
                return { caseId, ok: true, selection: parseSelection(request, await post(structuredClone(request))) };
            }
            catch (error) {
                return { caseId, ok: false, error: error instanceof Error ? error.message : String(error) };
            }
        }));
        results.push(...group);
    }
    return results;
}

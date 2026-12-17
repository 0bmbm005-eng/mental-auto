import { bindPositionedSelection, parsePositionedSelection, positionedSelectionSchema } from './positional-selection.js';
/** Keep every candidate but remove surrounding sentences and incidental IDs. */
export function focusSelection(original) {
    positionedSelectionSchema(original); // Validate identity before deriving a new request.
    const chars = Array.from(original.source);
    const first = Math.min(original.target.start, ...original.candidates.map(c => c.start));
    let start = first;
    while (start > 0 && !'。！？\n'.includes(chars[start - 1]))
        start--;
    let end = original.target.end;
    while (end < chars.length && !'。！？\n'.includes(chars[end]))
        end++;
    if (end < chars.length)
        end++;
    const focused = bindPositionedSelection({
        caseId: 'selection', source: chars.slice(start, end).join(''),
        target: { mentionId: 'target', coreQuote: original.target.coreQuote, start: original.target.start - start, end: original.target.end - start },
        candidates: original.candidates.map((c, i) => ({ candidateId: `choice${i + 1}`, quote: c.quote, start: c.start - start, end: c.end - start })),
    });
    return { original: structuredClone(original), focused, offset: start };
}
export function restoreSelection(context, content) {
    const expected = focusSelection(context.original);
    if (JSON.stringify(context) !== JSON.stringify(expected))
        throw new Error('Changed selection context');
    const selected = parsePositionedSelection(context.focused, content);
    const candidate = context.original.candidates[selected.rank - 1];
    // Revalidate against the complete original identity and original candidate.
    return parsePositionedSelection(context.original, JSON.stringify({
        caseId: context.original.caseId, mentionId: context.original.target.mentionId,
        requestId: context.original.requestId, candidateId: candidate.candidateId,
    }));
}

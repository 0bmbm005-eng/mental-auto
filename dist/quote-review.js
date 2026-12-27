// Optional structural review. No model call and no automatic correction.
import { bindPositionedSelection } from './positional-selection.js';
const pairs = new Map([['「', '」'], ['『', '』'], ['（', '）'], ['(', ')'], ['［', '］'], ['[', ']'], ['【', '】'], ['｛', '｝'], ['{', '}']]);
const closers = new Set(pairs.values());
export function inspectQuote(quote) { const stack = [], issues = []; for (const [index, ch] of Array.from(quote).entries()) {
    if (pairs.has(ch))
        stack.push({ ch, index });
    else if (closers.has(ch)) {
        if (stack.length && pairs.get(stack.at(-1).ch) === ch)
            stack.pop();
        else
            issues.push({ kind: 'unmatched-close', character: ch, index });
    }
} for (const s of stack)
    issues.push({ kind: 'unmatched-open', character: s.ch, index: s.index }); return issues; }
export function reviewQuote(input, selection) {
    const bound = bindPositionedSelection(input);
    const candidate = bound.candidates.find(c => c.candidateId === selection.candidateId);
    if (!candidate || candidate.quote !== selection.selectedQuote || candidate.start !== selection.start || candidate.end !== selection.end)
        throw Error('Selection does not match validated candidate');
    const issues = inspectQuote(candidate.quote);
    if (!issues.length)
        return { status: 'selected', selection: structuredClone(selection), reviewRequired: false };
    const delimiterOnly = (text) => Array.from(text).every(ch => pairs.has(ch) || closers.has(ch) || /\s/u.test(ch));
    const confirmationCandidates = bound.candidates.filter(c => {
        if (c.start > candidate.start || c.end < candidate.end || (c.start === candidate.start && c.end === candidate.end) || inspectQuote(c.quote).length)
            return false;
        const chars = Array.from(c.quote);
        return chars.slice(candidate.start - c.start, candidate.end - c.start).join('') === candidate.quote &&
            delimiterOnly(chars.slice(0, candidate.start - c.start).join('')) &&
            delimiterOnly(chars.slice(candidate.end - c.start).join(''));
    });
    return { status: 'abstain', reasonCode: 'quote_delimiter_review', reviewRequired: true, proposedSelection: structuredClone(selection), issues, confirmationCandidates: structuredClone(confirmationCandidates) };
}

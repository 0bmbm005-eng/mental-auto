import { sourceUnits } from './advice-audit.js';
export function isLogHeading(quote) {
    const text = quote.replace(/\r?\n$/u, '');
    const match = /^(?:# (\d{4}-\d{2}-\d{2})|## Entry (\d{4}-\d{2}-\d{2}) (?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d JST)$/u.exec(text);
    if (!match)
        return false;
    const date = match[1] ?? match[2], time = Date.parse(date + 'T00:00:00Z');
    return Number.isFinite(time) && new Date(time).toISOString().slice(0, 10) === date;
}
export function isEmptyMemoPlaceholder(quote) {
    return quote.replace(/\r?\n$/u, '') === '_No memo provided_';
}
export function isNonContentLogLine(quote) {
    return isLogHeading(quote) || isEmptyMemoPlaceholder(quote);
}
const occurrences = (source, quote) => {
    const positions = [];
    for (let at = source.indexOf(quote); at >= 0; at = source.indexOf(quote, at + 1))
        positions.push(at);
    return positions;
};
/** Adjust only uniquely positioned punctuation/connector boundaries, never kinds. */
export function normalizeEvidenceBoundaries(source, evidence) {
    const spans = evidence.map(e => { const found = occurrences(source, e.quote); return found.length === 1 ? { start: found[0], end: found[0] + e.quote.length } : null; });
    return evidence.map((e, i) => {
        const span = spans[i];
        if (!span)
            return { ...e };
        let quote = e.quote;
        const next = evidence[i + 1], nextSpan = spans[i + 1];
        if (e.kind === 'action' && next?.kind === 'observation' && nextSpan && quote.endsWith('たが') && /^[、, \t]*$/u.test(source.slice(span.end, nextSpan.start)) && nextSpan.start >= span.end)
            quote = quote.slice(0, -1);
        if (source[span.end] === '。' && !spans.some((other, j) => j !== i && other && other.start <= span.end && other.end > span.end))
            quote += '。';
        return { ...e, quote };
    });
}
/** Literal span accounting. Gaps are review candidates, not proved semantic omissions. */
export function evidenceSourceCoverage(log, evidence) {
    const chars = Array.from(log.content), covered = new Set(), ambiguousQuotes = [];
    for (const item of evidence) {
        const positions = occurrences(log.content, item.quote);
        if (positions.length !== 1) {
            ambiguousQuotes.push(item.quote);
            continue;
        }
        const start = Array.from(log.content.slice(0, positions[0])).length;
        for (let i = start; i < start + Array.from(item.quote).length; i++)
            covered.add(i);
    }
    const units = sourceUnits(log.content).filter(u => !isNonContentLogLine(u.quote)).map(unit => {
        const gaps = [];
        let start = -1;
        for (let i = unit.start; i <= unit.end; i++) {
            if (i < unit.end && !covered.has(i)) {
                if (start < 0)
                    start = i;
                continue;
            }
            if (start >= 0) {
                const quote = chars.slice(start, i).join('');
                // The excluded reverse conjunction and punctuation carry no new claim.
                if (!/^(?:[\s、,。！？!?]*|[\s、,]*が[、,\s]+)$/u.test(quote))
                    gaps.push({ quote, start, end: i });
                start = -1;
            }
        }
        return { ...unit, gaps };
    });
    return { date: log.date, method: 'literal-span-accounting', units, ambiguousQuotes: [...new Set(ambiguousQuotes)],
        reviewRequired: units.some(u => u.gaps.length) || ambiguousQuotes.length > 0,
        limitation: 'Unrepresented text and ambiguous positions require review. Span coverage is not semantic completeness.' };
}

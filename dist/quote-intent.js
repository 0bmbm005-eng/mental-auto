/** Validate declarations before candidate generation or model calls. */
export function resolveQuoteIntent(sources, all, ids) {
    if (!Array.isArray(sources) || sources.some(s => !s || typeof s.caseId !== 'string'))
        throw new Error('Expected candidate source array');
    if (all && ids.length)
        throw new Error('Use either --partial-quote-intended or --partial-quote-case');
    if (new Set(ids).size !== ids.length)
        throw new Error('Duplicate --partial-quote-case');
    const known = new Set(sources.map(s => s.caseId));
    for (const id of ids)
        if (!known.has(id))
            throw new Error(`Unknown partial quote case: ${id}`);
    return all ? known : new Set(ids);
}

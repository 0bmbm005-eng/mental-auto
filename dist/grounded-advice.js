/** Verbatim evidence output: classification remains a model judgment, not verified fact. */
export function groundedAdvice(input, days) {
    if (days.length !== input.logs.length)
        throw new Error('Missing evidence day');
    const ids = new Set();
    const evidence = days.flatMap((items, i) => items.map(item => {
        if (!['action', 'wish', 'inference', 'selfEvaluation', 'observation'].includes(item.kind) ||
            item.date !== input.logs[i].date || !input.logs[i].content.includes(item.quote) ||
            !item.quote.trim() || ids.has(item.id))
            throw new Error('Unmatched grounded evidence');
        ids.add(item.id);
        return { ...item };
    }));
    const groups = new Map();
    for (const item of evidence) {
        // Never generalize a wish, inference, or time-dependent reference into an executed pattern.
        // Require an expression boundary: object words such as たい焼き and 予定表
        // and the executed act 予定を立てた must not be mistaken for future execution.
        const wishOrPlan = /(?:たい|たかった)(?=と|です|が|けど|ので|から|のに|[、。！？!?]|\s*$)|(?:つもり|予定)(?=だ|で|が|は|に|と|[、。！？!?]|\s*$)/u.test(item.quote);
        if (item.kind !== 'action' || wishOrPlan || /かもしれ|なかった|ません|ない|同じ|それ|あれ|訂正|ではなく|じゃなく/.test(item.quote))
            continue;
        const items = groups.get(item.quote) ?? [];
        items.push(item);
        groups.set(item.quote, items);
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

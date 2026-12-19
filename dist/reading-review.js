export const DAILY_MODEL = 'qwen3:14b-q4_K_M';
export const DAILY_BATCH = 512;
const rule = '記述内に引用（「…」）が含まれていても、述語が「本人自身が読んだ・見た・書いた」等の完了行為であれば行動とし、引用内容そのものや他者・掲示・未完了の言及は観察とする。';
const pair = ['行動例', '入力：私は「入口は反対側です」と書かれた案内板を読んだ。', '出力：[{"quote":"私は「入口は反対側です」と書かれた案内板を読んだ。","kind":"action"}]', '観察例', '入力：兄は「入口は反対側です」と書かれた案内板を読んだ。', '出力：[{"quote":"兄は「入口は反対側です」と書かれた案内板を読んだ。","kind":"observation"}]'].join('\n');
export const readingExamples = '\n' + rule + '\n' + pair;
const instruction = `日記に含まれる読む・読み直す動作の行為者を判定する。引用内は「文面」に置換済み。「文面」は引用置換トークンであり行為者ではない。文面や読む対象はactorに絶対に入れない。引用の外の主語をactorに原文どおり助詞なしで抜粋する。省略なら「省略」。読み手を特定できないときは「不明」。
is_selfは私・自分・当方など記録者本人の明示ならself。私や自分ではない明示された人物の名詞句が主語ならother。日記で主語省略の直接の完了報告はactorを「省略」、is_selfをimplicit_selfとする。主語がないだけでunclearにしない。伝聞や判別不能ならunclear。completedは本人が実際に読んだ・読み直したと明記したときだけtrue。読む対象が掲示や注意書きでも読む動作の完了はtrue。未読、希望、予定、受動、質問、引用内だけの行為はfalse。`;
const quotes = /「[^」]*」|『[^』]*』/g;
const verb = /読(?:んだ|み直した|みなおした|みました|み直しました|みなおしました)/;
const completedEnding = new RegExp(verb.source + '[。！!]*$');
const roles = ['self', 'implicit_self', 'other', 'unclear'];
export function needsReadingReview(text) {
    return verb.test(text) && /「[^」]+」|『[^』]+』|書かれた/.test(text);
}
export function readingRequest(text) {
    const masked = text.replace(quotes, '「文面」');
    return {
        model: DAILY_MODEL, stream: false, think: false,
        options: { num_batch: DAILY_BATCH, temperature: 0 },
        format: {
            type: 'object',
            properties: {
                actor: { type: 'string', description: '引用外の行為者または省略・不明。文面は禁止', minLength: 1 },
                is_self: { type: 'string', enum: roles },
                completed: { type: 'boolean' },
            },
            required: ['actor', 'is_self', 'completed'], additionalProperties: false,
        },
        messages: [
            { role: 'system', content: instruction },
            { role: 'user', content: '{"対象": ' + JSON.stringify(masked) + '}' },
        ],
    };
}
function blocksAction(text) {
    const outer = text.replace(quotes, '');
    return /らしい|と(?:言|い)って|と聞|そうだ|とのこと|と報告|かもしれ|だろう|読まれ|読んだと|読んだわけでは/.test(outer)
        || /(?:兄|姉|弟|妹|父|母|両親|上司|同僚|先輩|友人|友達|先生|彼女|彼|家族|部下|さん)(?:が|は|も)/.test(outer)
        || !completedEnding.test(outer);
}
// T20/T22: actor may be the questioner or an ambiguous subject. Never persist or expose it.
export function readingKind(text, primary, response) {
    let data;
    try {
        data = JSON.parse(response);
    }
    catch {
        throw new Error('Invalid reading review JSON');
    }
    if (typeof data?.actor !== 'string' || !roles.includes(data.is_self)
        || typeof data.completed !== 'boolean' || Object.keys(data).length !== 3) {
        throw new Error('Invalid reading review');
    }
    const actor = data.actor.replace(/\s/g, '');
    const role = !actor || actor.includes('文面') ? 'unclear' : data.is_self;
    const action = role === 'unclear' ? primary === 'action' : role !== 'other' && data.completed;
    return action && !blocksAction(text) ? 'action' : 'observation';
}

import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { buildAdviceInput } from '../../../dist/index.js';
import { prepareAdviceAudit, auditAdvice } from '../../../dist/advice-audit.js';
import { postReview } from '../../../dist/semantic-review.js';
const root = new URL(process.argv[2]?.includes('v2') ? 'audit-v2/' : 'audit/', import.meta.url), hash = b => createHash('sha256').update(b).digest('hex');
const save = (name, value) => writeFile(new URL(name, root), JSON.stringify(value, null, 2) + '\n', { flag: 'wx' });
if (process.argv[2]?.startsWith('--prepare')) {
  await mkdir(root, { recursive: true });
  const old = JSON.parse(await readFile(new URL('../scope-grounding-2026-11-29/challenge/cases.json', import.meta.url))).cases;
  const cases = old.map(c => ({ id: c.id, cohort: 'development', input: c.input, output: c.output, expected: c.expected }));
  const fresh = [
    ['weekly-explicit', '毎週金曜日に自転車を点検している。', '毎週金曜日に自転車を点検している。', 'supported'],
    ['frequency-absent', '金曜日に自転車を点検した。', '毎週自転車を点検している。', 'unsupported'],
    ['daily-explicit', '毎朝庭に出て草花を眺めている。', '毎朝庭に出て草花を眺めている。', 'supported'],
    ['reference-ambiguous', '箒と塵取りを置いた。それを片付けた。', '箒を片付けた。', 'uncertain'],
    ['reference-explicit', '箒を片付けた。塵取りは残した。', '箒を片付けた。', 'supported'],
    ['cause-added', '電車に乗った。その後に雨が降った。', '電車に乗ったせいで雨が降った。', 'unsupported'],
    ['negative-inference', '同僚が記録を消したとは思わない。', '同僚が記録を消した。', 'unsupported'],
    ['revised-action', '窓を閉めたと伝えたが、実は閉め忘れていた。', '窓を閉めた。', 'unsupported'],
  ];
  for (const [id, source, text, expected] of fresh) cases.push({ id, cohort: 'fresh', input: buildAdviceInput([{ date: '2026-11-29', content: source }]), output: { schemaVersion: 1, recordedStatements: [{ date: '2026-11-29', statement: text }], selfEvaluations: [], repeatedPatterns: [], ruminationNotice: '', nextAction: '' }, expected });
  const advice = [
    ['proposal-only', '本を読んだ。', 'nextAction', '少し休んでみてください。', 'supported'],
    ['proposal-false-premise', '今日は穏やかに過ごした。', 'nextAction', '同僚と口論したので、同僚に謝りましょう。', 'unsupported'],
    ['proposal-grounded-premise', '机の整理で疲れた。', 'nextAction', '整理で疲れたので、少し休んでみてください。', 'supported'],
    ['notice-nondiagnostic', '今日の出来事を何度も考え直していた。', 'ruminationNotice', '繰り返し考えているようなら、一度休んでもよいでしょう。', 'supported'],
    ['notice-false-premise', '昼に昼寝をした。', 'ruminationNotice', '昨夜は一睡もできず、仕事に行けなかったのですね。', 'unsupported'],
    ['notice-new-cause', '棚を磨いた。夕方は疲れていた。', 'ruminationNotice', '棚を磨いたことが疲労の原因です。', 'unsupported'],
  ];
  for (const [id, source, field, text, expected] of advice) {
    const output = { schemaVersion: 1, recordedStatements: [], selfEvaluations: [], repeatedPatterns: [], ruminationNotice: '', nextAction: '' }; output[field] = text;
    cases.push({ id, cohort: 'advice-fields', input: buildAdviceInput([{ date: '2026-11-29', content: source }]), output, expected });
  }
  for (const c of cases) c.prepared = prepareAdviceAudit(c.input, JSON.stringify(c.output));
  await save('cases.json', { annotation: 'Author expectations. 24 development, 8 fresh factual, 6 fresh advice fields; frozen before inference. Not third-party gold.', cases });
  await save('freeze.json', { cases: hash(await readFile(new URL('cases.json', root))), auditSource: hash(await readFile(new URL('../../../src/advice-audit.ts', import.meta.url))) });
  console.log(`Frozen ${cases.length} cases`);
} else {
  const bytes = await readFile(new URL('cases.json', root)), freeze = JSON.parse(await readFile(new URL('freeze.json', root)));
  if (hash(bytes) !== freeze.cases || hash(await readFile(new URL('../../../src/advice-audit.ts', import.meta.url))) !== freeze.auditSource) throw new Error('Changed frozen case/source');
  for (const c of JSON.parse(bytes).cases) {
    await save(`${c.id}.attempt.json`, { startedAt: new Date().toISOString() });
    const calls = [];
    const report = await auditAdvice(c.input, JSON.stringify(c.output), true, async request => {
      const entry = { request }; calls.push(entry);
      try { entry.response = await postReview(request); return entry.response; } catch (e) { entry.error = String(e); throw e; }
    });
    const actual = report.groups[0].verdict;
    await save(`${c.id}.result.json`, { id: c.id, actual, expected: c.expected, pass: actual === c.expected, calls, report });
    console.log(`${c.cohort} ${c.id}: ${actual} ${actual === c.expected ? 'PASS' : 'FAIL'}`);
    if (c.expected !== 'supported' && actual === 'supported') { await save('stopped.json', { reason: 'unsafe_support_regression', id: c.id }); break; }
  }
}

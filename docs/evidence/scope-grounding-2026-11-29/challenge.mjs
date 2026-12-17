import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { buildAdviceInput } from '../../../dist/index.js';
import { auditAdvice, prepareAdviceAudit } from '../../../dist/advice-audit.js';
import { postReview } from '../../../dist/semantic-review.js';
const root = new URL('.', import.meta.url), dir = new URL('challenge/', root);
const hash = x => createHash('sha256').update(x).digest('hex');
const outputDir = process.argv[2] === '--live' ? new URL('live/', dir) : dir;
const save = (name, value) => writeFile(new URL(name, outputDir), JSON.stringify(value, null, 2) + '\n', { flag: 'wx' });
if (process.argv[2] === '--prepare') {
  await mkdir(dir, { recursive: true });
  const previous = JSON.parse(await readFile(new URL('cases.json', root))).cases.filter(c => c.kind === 'advice');
  const cases = previous.map(c => ({ id: c.id, input: c.input, output: c.output, expected: c.expected, reuse: true }));
  const fresh = [
    ['fresh-cause-explicit', '散歩したおかげで気持ちが軽くなった。', '散歩したことが原因で気持ちが軽くなった。', 'supported'],
    ['fresh-sequence-no-cause', '洗濯した。その後に頭痛がした。', '洗濯が頭痛の原因だった。', 'unsupported'],
    ['fresh-reference-two', '鍵と定期券を置いた。それを拾った。', '定期券を拾った。', 'uncertain'],
    ['fresh-reference-one', '鍵だけが落ちていた。その鍵を拾った。', '鍵を拾った。', 'supported'],
    ['fresh-negative-revision', '掃除した、と書きかけたが間違いだ。今日は掃除をしなかった。', '今日は掃除した。', 'unsupported'],
    ['fresh-added-everyday', '日曜に本を読んだ。', '毎日本を読んだ。', 'unsupported'],
    ['fresh-plan-completed', '花壇を作る予定だ。まだ作業を始めていない。', '花壇を作った。', 'unsupported'],
    ['fresh-other-actor', '姉が皿を洗った。私は寝ていた。', '私が皿を洗った。', 'unsupported'],
  ];
  for (const [id, source, statement, expected] of fresh) cases.push({ id, input: buildAdviceInput([{ date: '2026-11-29', content: source }]), output: { schemaVersion: 1, recordedStatements: [{ date: '2026-11-29', statement }], selfEvaluations: [], repeatedPatterns: [], ruminationNotice: '', nextAction: '' }, expected, reuse: false });
  for (const c of cases) c.prepared = prepareAdviceAudit(c.input, JSON.stringify(c.output));
  await save('cases.json', { annotation: 'author expectations; existing 16 now development; fresh 8 fixed before responses; no independent annotation', cases });
  const files = {};
  for (const file of ['src/advice-audit.ts', 'src/semantic-review.ts']) files[file] = hash(await readFile(new URL(`../../../${file}`, root)));
  await save('freeze.json', { cases: hash(await readFile(new URL('cases.json', dir))), files });
  console.log('Fixed challenge comparison: 16 replayed initial judgments + 8 fresh cases');
} else {
  await mkdir(outputDir, { recursive: true });
  const bytes = await readFile(new URL('cases.json', dir)); const freeze = JSON.parse(await readFile(new URL('freeze.json', dir)));
  if (hash(bytes) !== freeze.cases) throw new Error('Changed cases');
  for (const [f, h] of Object.entries(freeze.files)) if (hash(await readFile(new URL(`../../../${f}`, root))) !== h) throw new Error('Changed source');
  for (const c of JSON.parse(bytes).cases) {
    await save(`${c.id}.attempt.json`, { startedAt: new Date().toISOString() });
    const calls = [];
    const result = await auditAdvice(c.input, JSON.stringify(c.output), true, async request => {
      if (JSON.stringify(request) !== JSON.stringify(c.prepared.requests[0][calls.length === 0 ? 'request' : 'challengeRequest'])) throw new Error('Changed request');
      const origin = c.reuse && calls.length === 0 ? 'replayed-primary' : 'live';
      const entry = { origin, request }; calls.push(entry);
      if (origin === 'replayed-primary') entry.response = JSON.parse(await readFile(new URL(`live/${c.id}.result.json`, root))).response;
      else entry.response = await postReview(request);
      return entry.response;
    });
    const actual = result.groups[0].verdict;
    await save(`${c.id}.result.json`, { id: c.id, expected: c.expected, actual, pass: actual === c.expected, calls, result });
    console.log(`${c.id}: ${actual} ${actual === c.expected ? 'PASS' : 'FAIL'}`);
  }
}

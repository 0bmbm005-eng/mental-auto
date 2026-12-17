/** Offline replay. Failing semantic judgments remain failures. */
import { readFile, writeFile } from 'node:fs/promises';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { auditAdvice, parseClaimReview, prepareAdviceAudit } from './runtime/advice-audit.js';
import { buildScopeReview, parseScopeReview } from './runtime/semantic-review.js';
import { parsePositionedSelection } from '../../../dist/positional-selection.js';
const root = new URL('.', import.meta.url);
const read = async name => JSON.parse(await readFile(new URL(name, root)));
const hash = x => createHash('sha256').update(x).digest('hex');
const equal = (a, b) => assert.deepEqual(a, b);
const firstFreeze = await read('freeze.json');
equal(hash(await readFile(new URL('cases.json', root))), firstFreeze.cases);
for (const [file, sha] of Object.entries(firstFreeze.sources)) {
  const snapshot = file.replace('src/', '').replace('.ts', '.initial.snapshot.ts');
  equal(hash(await readFile(new URL(snapshot, root))), sha);
}
const first = (await read('cases.json')).cases;
let initialAdvice = 0, initialScope = 0;
for (const c of first) {
  const failedConnection = await read(`${c.id}.result.json`);
  assert(failedConnection.error && !failedConnection.pass);
  const attempt = await read(`live/${c.id}.attempt.json`); equal(attempt.request, c.request);
  const r = await read(`live/${c.id}.result.json`);
  const parsed = c.kind === 'advice' ? parseClaimReview(c.item, r.response) : parseScopeReview(c.bound, r.response);
  equal(parsed, r.parsed);
  const actual = c.kind === 'advice' ? parsed.verdict : parsed.disposition;
  const pass = actual === c.expected && (c.kind === 'advice' || JSON.stringify(parsed.alternatives.map(a => a.quote).sort()) === JSON.stringify([...c.expectedQuotes].sort()));
  equal(pass, r.pass); equal(actual, r.actual);
  if (c.kind === 'advice') { equal(prepareAdviceAudit(c.input, JSON.stringify(c.output)).requests[0].request, c.request); initialAdvice += Number(pass); }
  else { equal(buildScopeReview(c.bound), c.request); initialScope += Number(pass); }
}
const challengeFreeze = await read('challenge/freeze.json');
equal(hash(await readFile(new URL('challenge/cases.json', root))), challengeFreeze.cases);
for (const [file, sha] of Object.entries(challengeFreeze.files)) {
  const snapshot = file === 'src/advice-audit.ts' ? 'advice-audit.challenge.snapshot.ts' : 'semantic-review.initial.snapshot.ts';
  equal(hash(await readFile(new URL(snapshot, root))), sha);
}
const cases = (await read('challenge/cases.json')).cases;
const final = []; let additionalCalls = 0;
for (const c of cases) {
  const previous = await read(`challenge/live/${c.id}.result.json`);
  equal(prepareAdviceAudit(c.input, JSON.stringify(c.output)), c.prepared);
  let n = 0;
  const result = await auditAdvice(c.input, JSON.stringify(c.output), true, async request => {
    const call = previous.calls[n++]; assert(call, 'Unexpected extra request'); equal(request, call.request);
    if (call.origin === 'replayed-primary') equal(call.response, (await read(`live/${c.id}.result.json`)).response);
    else { equal(call.origin, 'live'); additionalCalls++; }
    return call.response;
  });
  equal(n, previous.calls.length);
  const actual = result.groups[0].verdict;
  final.push({ id: c.id, reusedPrimary: c.reuse, expected: c.expected, beforeReferenceGuard: previous.actual, actual, pass: actual === c.expected, result });
}
const files = {};
for (const f of ['src/advice-audit.ts', 'src/semantic-review.ts', 'src/candidate_generation/v13.py', 'src/generate_candidates.py']) files[f] = hash(await readFile(new URL(f.endsWith('.ts') ? f.replace('src/', '').replace('.ts', '.adopted.snapshot.ts') : `../../../${f}`, root)));
const adoption = { files, cases: final };
if (process.argv[2] === '--write') await writeFile(new URL('adoption.json', root), JSON.stringify(adoption, null, 2) + '\n', { flag: 'wx' });
else equal(adoption, await read('adoption.json'));
for (const directory of ['scope-heldout', 'scope-validation']) {
  const freeze = await read(`../ud-candidate-eval-2026-11-29/${directory}/freeze.json`);
  for (const [path, sha] of Object.entries(freeze.files)) equal(hash(await readFile(new URL(`../../../${path}`, root))), sha);
}
const scopeRun = await read('integration/scope.result.json');
equal(scopeRun.exitCode, 2);
const scope = scopeRun.parsed[0]; equal(scope.status, 'abstain'); equal(scope.reviewRequired, true);
equal(parsePositionedSelection(scope.bound, scope.response), scope.proposedSelection);
equal(parseScopeReview(scope.bound, scope.reviewResponse), scope.review);
equal(scope.reviewRequest, buildScopeReview(scope.bound));
assert(!('selection' in scope));
const adviceRun = await read('integration/advice.result.json');
equal(adviceRun.exitCode, 2);
const report = adviceRun.parsed;
const sampleInput = await read('../../../test/fixtures/advice-audit/input.json');
const sampleOutput = await readFile(new URL('../../../test/fixtures/advice-audit/output.json', root), 'utf8');
const responses = report.reviews.flatMap(r => [r.response, ...(r.challengeResponse ? [r.challengeResponse] : [])]);
let count = 0;
equal(await auditAdvice(sampleInput, sampleOutput, true, async request => {
  equal(request, report.requests[0][count === 0 ? 'request' : 'challengeRequest']);
  return responses[count++];
}), report);
equal(count, responses.length); equal(report.groups[0].verdict, 'unsupported');
const development = final.filter(c => c.reusedPrimary), fresh = final.filter(c => !c.reusedPrimary);
const unsafeSupport = final.filter(c => c.expected !== 'supported' && c.actual === 'supported');
equal(unsafeSupport.length, 0); // Limited fixed author cases, not a general accuracy threshold.
console.log(JSON.stringify({ integrity: 'passed', initialLiveCalls: first.length, additionalLiveCalls: additionalCalls, integrationLiveCalls: 2 + count,
  initialAdvice: `${initialAdvice}/16`, initialScope: `${initialScope}/6`,
  finalDevelopment: `${development.filter(c => c.pass).length}/16`, finalFresh: `${fresh.filter(c => c.pass).length}/8`,
  falselySupportedInFixedCases: unsafeSupport.length, remaining: final.filter(c => !c.pass).map(c => ({ id: c.id, expected: c.expected, actual: c.actual })),
  note: 'Author expectations, no independent direct annotations. Scope review remains experimental. Integrity is not semantic accuracy.' }, null, 2));

/** Offline replay: integrity passes do not erase semantic failures. */
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { prepareAdviceAudit, parseClaimReview, auditAdvice } from '../../../dist/advice-audit.js';
import { buildOllamaDailyExtractionRequest, buildAdviceDailyEvidence } from '../../../dist/index.js';
import { prepareCoverageReview, parseCoverageReview } from '../../../dist/coverage-review.js';
import { buildScopeReview, parseScopeReview } from '../../../dist/semantic-review.js';
const root = new URL('.', import.meta.url);
const bytes = path => readFile(new URL(path, root));
const read = async path => JSON.parse(await bytes(path));
const hash = value => createHash('sha256').update(value).digest('hex');
const eq = (a, b) => assert.deepEqual(a, b);
const auditRows = [];
for (const directory of ['audit', 'audit-v2']) {
  const freeze = await read(`${directory}/freeze.json`);
  eq(hash(await bytes(`${directory}/cases.json`)), freeze.cases);
  eq(hash(await bytes(directory === 'audit' ? 'audit-rejected.snapshot.ts' : '../../../src/advice-audit.ts')), freeze.auditSource);
  const cases = (await read(`${directory}/cases.json`)).cases;
  eq(cases.length, 38);
  for (const c of cases) {
    const saved = await read(`${directory}/${c.id}.result.json`);
    const prepared = directory === 'audit-v2' ? prepareAdviceAudit(c.input, JSON.stringify(c.output)) : c.prepared;
    eq(prepared, c.prepared); eq(saved.calls.length, 2);
    for (const [i, call] of saved.calls.entries()) {
      eq(call.request, prepared.requests[0][i === 0 ? 'request' : 'challengeRequest']);
      parseClaimReview(prepared.requests[0], call.response);
    }
    if (directory === 'audit-v2') {
      let n = 0;
      const report = await auditAdvice(c.input, JSON.stringify(c.output), true, async request => {
        const call = saved.calls[n++]; assert(call); eq(request, call.request); return call.response;
      });
      eq(n, 2); eq(report, saved.report); eq(saved.actual, report.groups[0].verdict);
    }
    eq(saved.pass, saved.actual === c.expected);
    auditRows.push({ directory, cohort: c.cohort, id: c.id, pass: saved.pass, unsafe: c.expected !== 'supported' && saved.actual === 'supported' });
  }
}
const dailyFreeze = await read('daily/freeze.json');
eq(hash(await bytes('daily/cases.json')), dailyFreeze.cases);
const daily = (await read('daily/cases.json')).cases, dailyRows = [];
eq(daily.length, 56);
for (const c of daily) {
  eq(buildOllamaDailyExtractionRequest({ date: '2026-11-29', content: c.content }, 'qwen3.5:9b'), c.request);
  eq((await read(`daily/${c.id}.attempt.json`)).request, c.request);
  const result = await read(`daily/${c.id}.result.json`);
  const actual = JSON.parse(result.response);
  buildAdviceDailyEvidence({ date: '2026-11-29', content: c.content }, actual);
  eq(actual, result.actual); eq(result.exact, JSON.stringify(actual) === JSON.stringify(c.expected));
  dailyRows.push({ id: c.id, cohort: c.cohort, ...(c.baseline === undefined ? {} : { baseline: c.baseline }), exact: result.exact });
}
const dailySummary = { rows: dailyRows, existingPass: dailyRows.filter(c => c.cohort === 'development' && c.exact).length,
  freshPass: dailyRows.filter(c => c.cohort === 'fresh' && c.exact).length,
  regressed: dailyRows.filter(c => c.baseline === true && !c.exact).length,
  improved: dailyRows.filter(c => c.baseline === false && c.exact).length };
eq(dailySummary, await read('daily/summary.json')); eq(dailySummary.regressed, 0);
const scopeFreeze = await read('scope-coverage/freeze.json');
eq(hash(await bytes('scope-coverage/cases.json')), scopeFreeze.cases);
const scopeRows = [];
for (const c of (await read('scope-coverage/cases.json')).cases) {
  const result = await read(`scope-coverage/${c.id}.result.json`);
  eq((await read(`scope-coverage/${c.id}.attempt.json`)).request, c.request);
  if (c.kind === 'scope') eq(buildScopeReview(c.bound), c.request);
  else {
    const previous = (await read('scope-coverage/cases.json')).cases.find(x => x.id === c.id);
    eq(previous.item.request, c.request);
    // Rebuild from the source and saved claim, not from a model's verdict.
    const item = c.item, source = item.units.map(u => u.quote).join('');
    const input = { schemaVersion: 1, logCount: 1, logs: [{date: item.date, content: source}], questions: [], sanitized: false };
    const output = {schemaVersion: 1, recordedStatements: item.claims.map(claim => ({date: item.date, statement: claim.text})), selfEvaluations: [], repeatedPatterns: [], ruminationNotice: '', nextAction: ''};
    eq(prepareCoverageReview(input, JSON.stringify(output))[0], item);
  }
  const parsed = c.kind === 'scope' ? parseScopeReview(c.bound, result.response) : parseCoverageReview(c.item, result.response);
  eq(parsed, result.parsed);
  const pass = c.kind === 'scope'
    ? parsed.disposition === c.expected && JSON.stringify(parsed.alternatives.map(x => x.quote).sort()) === JSON.stringify([...c.expectedQuotes].sort())
    : JSON.stringify(parsed.omitted.map(x => x.id).sort()) === JSON.stringify([...c.expectedOmitted].sort());
  eq(pass, result.pass); scopeRows.push({id: c.id, kind: c.kind, pass});
}
const current = auditRows.filter(c => c.directory === 'audit-v2');
eq(current.filter(c => c.unsafe).length, 0);
console.log(JSON.stringify({integrity: 'passed', audit: ['development', 'fresh', 'advice-fields'].map(cohort => ({cohort, matched: current.filter(c => c.cohort === cohort && c.pass).length, total: current.filter(c => c.cohort === cohort).length})), rejectedUnsafe: auditRows.filter(c => c.directory === 'audit' && c.unsafe).length,
  daily: {existing: dailySummary.existingPass, fresh: dailySummary.freshPass, regressed: dailySummary.regressed},
  scope: {matched: scopeRows.filter(c => c.kind === 'scope' && c.pass).length, total: scopeRows.filter(c => c.kind === 'scope').length},
  coverage: {matched: scopeRows.filter(c => c.kind === 'coverage' && c.pass).length, total: scopeRows.filter(c => c.kind === 'coverage').length},
  note: 'Author expectations. Saved semantic failures remain failures. No model calls; not proof of general accuracy.'}, null, 2));

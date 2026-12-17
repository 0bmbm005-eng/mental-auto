import assert from 'node:assert/strict';
import fs from 'node:fs';

const read = name => JSON.parse(fs.readFileSync(new URL(name, import.meta.url)));
const canonical = patterns => [...patterns].sort((a, b) => a.summary.localeCompare(b.summary));
for (const prefix of ['baseline', 'candidate', 'regression', 'revised']) {
  const cases = read(`${prefix}-cases.json`);
  const rows = read(`${prefix}-results.json`);
  const calls = read(`${prefix}-calls.json`);
  assert.equal(rows.length, cases.length * 3);
  let passed = 0, quotes = 0;
  for (const c of cases) {
    const trials = rows.filter(row => row.id === c.id);
    assert.deepEqual(trials.map(row => row.trial), [1, 2, 3]);
    for (const row of trials) {
      assert.equal(row.error, undefined);
      const pass = JSON.stringify(canonical(row.patterns)) === JSON.stringify(canonical(c.expected));
      assert.equal(row.pass, pass);
      if ((prefix === 'baseline' && c.id === 'V4') || (prefix === 'regression' && c.id === 'C8')) assert.equal(pass, false);
      else assert.equal(pass, true);
      passed += Number(pass);
      assert.equal(row.extractions.length, c.logs.length);
      for (const [i, extraction] of row.extractions.entries()) {
        assert.equal(extraction.date, c.logs[i].date);
        for (const action of extraction.actions) {
          assert.ok(action.targetQuote.trim() && c.logs[i].content.includes(action.targetQuote));
          quotes++;
        }
      }
      const requests = calls.filter(call => call.id === c.id && call.trial === row.trial);
      assert.ok(requests.length >= c.logs.length);
      for (const {request, response} of requests) {
        assert.equal(request.model, 'qwen3.5:9b');
        assert.equal(request.think, false);
        assert.equal(request.stream, false);
        assert.deepEqual(request.options, {temperature: 0});
        assert.equal(response.done, true);
      }
      const extractions = requests.filter(call => call.request.format.properties.actions);
      assert.deepEqual(extractions.map(call => call.request.messages[1].content), c.logs.map(log => log.content));
      assert.deepEqual(extractions.map(call => JSON.parse(call.response.message.content).actions), row.extractions.map(day => day.actions));
    }
  }
  console.log(`${prefix}: ${passed}/${rows.length} trials, ${quotes}/${quotes} verbatim target quotes`);
}
const adopted = fs.readFileSync(new URL('../../../src/experimental-patterns.ts', import.meta.url), 'utf8');
assert.ok(adopted.includes('対象を分割する前に文末まで読み'));
const candidate = read('revised-calls.json').find(call => call.request.format.properties.actions).request;
const actual = read('adopted-request.json');
assert.deepEqual(candidate.messages[0], actual.messages[0]);
console.log('Revised policy equals the built implementation policy.');

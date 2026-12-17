import { execFileSync } from 'node:child_process';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
const cases = [
  ['窓辺で育てていた\n苗を植え替えた。', '苗', '窓辺で育てていた'],
  ['昨日届いた\r\n箱を開けた。', '箱', '昨日届いた'],
  ['😀棚で見つけた \n\t鍵を返した。', '鍵', '😀棚で見つけた'],
  ['庭で拾った\n貝殻を洗った。', '貝殻', '庭で拾った'],
  ['今日は\n袋を片付けた。', '袋', null],
  ['窓を拭いた。\n机を片付けた。', '机', null],
  ['昨日届いた\n\n箱を開けた。', '箱', null],
  ['昨日届いた\r\n \r\n箱を開けた。', '箱', null],
];
const inputs = cases.map(([source, noun], i) => {
  const start = Array.from(source.slice(0, source.indexOf(noun))).length;
  return { caseId: `layout-${i}`, source, target: { mentionId: `target-${i}`, coreQuote: noun, start, end: start + Array.from(noun).length } };
});
const directory = fileURLToPath(new URL('../src/candidate_generation', import.meta.url));
const code = 'import sys,json;sys.path.insert(0,sys.argv[1]);import v14;print(json.dumps([v14.generate(v) for v in json.load(sys.stdin)],ensure_ascii=False))';
const rows = JSON.parse(execFileSync(process.env.MENTAL_AUTO_PYTHON || 'python3', ['-B', '-c', code, directory], { input: JSON.stringify(inputs), encoding: 'utf8' }));
for (const [i, row] of rows.entries()) {
  const expected = cases[i][2];
  if (expected === null) assert.equal(row.candidates.length, 0, inputs[i].caseId);
  else assert(row.candidates.some(c => c.quote === expected), inputs[i].caseId);
  for (const candidate of row.candidates) {
    assert.equal(Array.from(inputs[i].source).slice(candidate.start, candidate.end).join(''), candidate.quote);
    assert(candidate.end <= inputs[i].target.start);
    assert(!/[\r\n\t ]$/u.test(candidate.quote));
  }
}
console.log('Single target-line gap checks passed (8 authored cases; verbatim positions, CRLF, Unicode, paragraph and sentence boundaries; no model calls)');

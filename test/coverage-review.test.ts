import { expect, it, vi } from 'vitest';
import { buildAdviceInput } from '../src/index.js';
import { prepareCoverageReview, parseCoverageReview, reviewCoverage } from '../src/coverage-review.js';
const input = buildAdviceInput([{ date: '2026-11-29', content: '😀窓を開けた。床を拭いた。' }]);
const content = JSON.stringify({ schemaVersion: 1, recordedStatements: [{ date: '2026-11-29', statement: '窓を開けた。' }], selfEvaluations: [], repeatedPatterns: [], ruminationNotice: '', nextAction: '床を拭いてみては。' });
it('previews without calls and never treats proposed future actions as coverage of recorded facts', async () => {
  const post = vi.fn(); const preview = await reviewCoverage(input, content, false, post);
  expect(post).not.toHaveBeenCalled(); expect(preview.requests[0].claims).toHaveLength(1);
  const item = preview.requests[0];
  const parsed = parseCoverageReview(item, JSON.stringify({ coverageId: item.coverageId, coveredIds: ['u1'], omittedIds: ['u2'], uncertainIds: [], nonContentIds: [] }));
  expect(parsed.omitted[0]).toEqual({ id: 'u2', quote: '床を拭いた。', start: 7, end: 13 });
});
it('rejects missing, duplicate, foreign and cross-bound IDs and fails closed', async () => {
  const item = prepareCoverageReview(input, content)[0];
  for (const patch of [{ coveredIds: ['u1'] }, { coveredIds: ['u1', 'u2'], omittedIds: ['u2'] }, { coveredIds: ['u1', 'foreign'] }, { coverageId: 'foreign', coveredIds: ['u1', 'u2'] }])
    expect(() => parseCoverageReview(item, JSON.stringify({ coverageId: item.coverageId, coveredIds: [], omittedIds: [], uncertainIds: [], nonContentIds: [], ...patch }))).toThrow();
  const result = await reviewCoverage(input, content, true, async () => { throw new Error('offline'); });
  expect(result.status === 'reviewed' && result.results[0].status).toBe('error');
});
it('checks every initially covered unit and preserves missing details without promoting omitted units', async () => {
  const item = prepareCoverageReview(input, content)[0];
  const post = vi.fn(async (request: { messages: { content: string }[] }) => {
    const payload = JSON.parse(request.messages[1].content);
    return 'originalSentence' in payload
      ? JSON.stringify({ coverageId: item.coverageId, unitId: payload.unitId, verdict: 'missing', missingQuotes: ['窓を開けた。'] })
      : JSON.stringify({ coverageId: item.coverageId, coveredIds: ['u1'], omittedIds: ['u2'], uncertainIds: [], nonContentIds: [] });
  });
  const result = await reviewCoverage(input, content, true, post);
  expect(post).toHaveBeenCalledTimes(2);
  expect(result.status === 'reviewed' && result.results[0]).toMatchObject({ status: 'reviewed', covered: [], omitted: item.units, initialReview: { covered: [item.units[0]] }, confirmations: [{ result: { missingQuotes: ['窓を開けた。'] } }] });
});
it('keeps an invalid confirmation response and fails closed rather than retaining the initial covered result', async () => {
  const item = prepareCoverageReview(input, content)[0]; let n = 0;
  const result = await reviewCoverage(input, content, true, async () => ++n === 1
    ? JSON.stringify({ coverageId: item.coverageId, coveredIds: ['u1'], omittedIds: ['u2'], uncertainIds: [], nonContentIds: [] }) : '{invalid');
  expect(result.status === 'reviewed' && result.results[0]).toMatchObject({ status: 'error', confirmations: [{ response: '{invalid' }] });
});
it('rechecks non-content claims for real text but skips only canonical generated headings', async () => {
 const source=buildAdviceInput([{date:'2026-11-29',content:'# 2026-11-29\n# 今日は眠れなかった\n歩いた。'}]);
 const item=prepareCoverageReview(source,content)[0];
 const post=vi.fn(async(request:{messages:{content:string}[]})=>{const data=JSON.parse(request.messages[1].content);return JSON.stringify('originalSentence' in data?{coverageId:item.coverageId,unitId:data.unitId,verdict:'missing',missingQuotes:[data.originalSentence]}:{coverageId:item.coverageId,coveredIds:[],omittedIds:[],uncertainIds:[],nonContentIds:item.units.map(u=>u.id)});});
 const result=await reviewCoverage(source,content,true,post);
 expect(post).toHaveBeenCalledTimes(3);
 expect(result.status==='reviewed'&&result.results[0]).toMatchObject({nonContent:[item.units[0]],omitted:item.units.slice(1)});
});
it('preserves successful confirmations when another confirmation fails', async()=>{
 const item=prepareCoverageReview(input,content)[0];let n=0;
 const result=await reviewCoverage(input,content,true,async()=>++n===1?JSON.stringify({coverageId:item.coverageId,coveredIds:['u1','u2'],omittedIds:[],uncertainIds:[],nonContentIds:[]}):n===2?JSON.stringify({coverageId:item.coverageId,unitId:'u1',verdict:'retained',missingQuotes:[]}):'{invalid');
 expect(result.status==='reviewed'&&result.results[0]).toMatchObject({status:'error',covered:[item.units[0]],uncertain:[item.units[1]],confirmations:[{result:{verdict:'retained'}},{response:'{invalid'}]});
});

import { expect, it, vi } from 'vitest';
import { buildAdviceDailyEvidence, buildAdviceInput, createGroundedAdviceProvider, createOllamaDailyExtractionProvider } from '../src/index.js';
import { evidenceSourceCoverage, isLogHeading, normalizeEvidenceBoundaries } from '../src/evidence-boundaries.js';
import { groundedSourceCoverage, isEmptyMemoPlaceholder, isNonContentLogLine } from '../src/grounded-advice.js';
const day = (content: string, date = '2026-11-29') => ({ date, content });
const response = (value: unknown) => new Response(JSON.stringify({ done: true, done_reason: 'stop', message: { content: JSON.stringify(value) } }));
const split = [{ quote: '道具を並べて', kind: 'action' }, { quote: '作業を始めたい。', kind: 'wish' }];
const evidence = (source: string, items: unknown) => buildAdviceDailyEvidence(day(source), items);
it('normalizes unique connector and full-stop boundaries without changing kinds or repeated positions', () => {
 const source = 'ベルを押したが、返答は聞き取れなかった。';
 const result = normalizeEvidenceBoundaries(source, evidence(source, [{ quote: 'ベルを押したが', kind: 'action' }, { quote: '返答は聞き取れなかった', kind: 'observation' }]));
 expect(result.map(({quote,kind})=>({quote,kind}))).toEqual([{ quote: 'ベルを押した', kind: 'action' }, { quote: '返答は聞き取れなかった。', kind: 'observation' }]);
 expect(evidenceSourceCoverage(day(source), result).reviewRequired).toBe(false);
 const repeated = evidence('走った。走った。', [{ quote: '走った', kind: 'action' }]);
 expect(normalizeEvidenceBoundaries('走った。走った。', repeated)).toEqual(repeated);
});
it('counts Unicode positions, omitted clauses and repeated quotes conservatively', () => {
 const source = '😀窓を開けた。床は拭かなかった。';
 const report = evidenceSourceCoverage(day(source), evidence(source, [{ quote: '😀窓を開けた。', kind: 'action' }]));
 expect(report.units.flatMap(u=>u.gaps)).toEqual([{ quote: '床は拭かなかった。', start: 7, end: 16 }]);
 expect(report.reviewRequired).toBe(true);
 expect(evidenceSourceCoverage(day('走った。走った。'), evidence('走った。走った。', [{ quote:'走った。', kind:'action' }]))).toMatchObject({ ambiguousQuotes:['走った。'], reviewRequired:true });
});
it('excludes only valid generated headings and empty memo placeholders from literal accounting', () => {
 expect(isLogHeading('# 2026-02-30')).toBe(false);
 expect(isLogHeading('## Entry 2026-11-29 25:00:00 JST')).toBe(false);
 expect(isEmptyMemoPlaceholder('_No memo provided_')).toBe(true);
 expect(isEmptyMemoPlaceholder('_No memo provided_\n')).toBe(true);
 expect(isEmptyMemoPlaceholder('メモ: _No memo provided_')).toBe(false);
 expect(isNonContentLogLine('# 2026-11-29\n')).toBe(true);
 expect(isNonContentLogLine('_No memo provided_\n')).toBe(true);
 expect(evidenceSourceCoverage(day('# 2026-11-29\n## Entry 2026-11-29 12:00:00 JST\n'), []).reviewRequired).toBe(false);
 expect(groundedSourceCoverage(day('# 2026-11-29\n\n_No memo provided_\n'), []).reviewRequired).toBe(false);
 expect(groundedSourceCoverage(day('# 2026-11-29\n\n_No memo provided_\n\n## Entry 2026-11-29 12:00:00 JST\n\n_No memo provided_\n'), []).reviewRequired).toBe(false);
 expect(evidenceSourceCoverage(day('# 今日は休めなかった'), []).reviewRequired).toBe(true);
 expect(groundedSourceCoverage(day('メモ: _No memo provided_'), []).reviewRequired).toBe(true);
});
it('excludes only leading bullet-only gaps when the following text is present', () => {
 const bullet1 = '・歩いた。';
 expect(groundedSourceCoverage(day(bullet1), evidence(bullet1, [{ quote: '歩いた。', kind: 'action' }])).reviewRequired).toBe(false);
 const bullet2 = '- 休んだ。';
 expect(groundedSourceCoverage(day(bullet2), evidence(bullet2, [{ quote: '休んだ。', kind: 'action' }])).reviewRequired).toBe(false);
 expect(groundedSourceCoverage(day('- 休んだ。'), []).reviewRequired).toBe(true);
 const midDot = '読書・散歩';
 expect(groundedSourceCoverage(day(midDot), evidence(midDot, [{ quote: '読書', kind: 'action' }, { quote: '散歩', kind: 'action' }])).reviewRequired).toBe(true);
 const signedMinus = '-5点だった。';
 expect(groundedSourceCoverage(day(signedMinus), evidence(signedMinus, [{ quote: '5点だった。', kind: 'observation' }])).reviewRequired).toBe(true);
 const signedPlus = '+2kgだった。';
 expect(groundedSourceCoverage(day(signedPlus), evidence(signedPlus, [{ quote: '2kgだった。', kind: 'observation' }])).reviewRequired).toBe(true);
 expect(groundedSourceCoverage(day('・'), []).reviewRequired).toBe(true);
});
it('skips model calls for days containing only generated headings and empty memo placeholders', async () => {
 const logs = [
  day('# 2026-11-28\n\n_No memo provided_\n', '2026-11-28'),
  day('# 2026-11-29\n\n_No memo provided_\n\n## Entry 2026-11-29 12:00:00 JST\n\n歩いた。\n', '2026-11-29'),
 ];
 const post = vi.fn<typeof fetch>(async () => response([{ quote: '歩いた。', kind: 'action' }]));
 const result = JSON.parse(await createGroundedAdviceProvider('local', undefined, post)(buildAdviceInput(logs)));
 expect(post).toHaveBeenCalledTimes(1);
 expect(result.status).toBe('reviewed');
 expect(result.reviewRequired).toBe(false);
 expect(result.evidence.map((e: { date: string; quote: string }) => [e.date, e.quote])).toEqual([['2026-11-29', '歩いた。']]);
 expect(result.sourceCoverage.map((c: { date: string; reviewRequired: boolean }) => [c.date, c.reviewRequired])).toEqual([
  ['2026-11-28', false],
  ['2026-11-29', false],
 ]);
});
it('preserves independent evidence and later days when one scope is uncertain', async () => {
 const logs = [day('本を読んだ。道具を並べて、作業を始めたい。','2026-11-28'), day('歩いた。')];
 const post = vi.fn<typeof fetch>(async (_url, options) => {
  const data = JSON.parse(JSON.parse(options!.body as string).messages[1].content);
  return response(data.reviewId ? { reviewId:data.reviewId, decision:'uncertain' } : data.content.includes('本') ? [{ quote:'本を読んだ。', kind:'action' }, ...split] : [{ quote:'歩いた。', kind:'action' }]);
 });
 const result=JSON.parse(await createGroundedAdviceProvider('local', undefined, post)(buildAdviceInput(logs)));
 expect(result.status).toBe('review-required'); expect(result.processingErrors).toEqual([]);
 expect(result.evidence.map((e:{quote:string})=>e.quote)).toEqual(['本を読んだ。','歩いた。']);
 expect(result.reviewIssues[0].proposals).toHaveLength(2);
 expect(result.sourceCoverage[0].reviewRequired).toBe(true);
});
it.each(['transport','invalid'])('keeps other days after %s failure and reports a processing error', async mode => {
 const post=vi.fn<typeof fetch>(async (_url,options)=>{const data=JSON.parse(JSON.parse(options!.body as string).messages[1].content);
 if(data.reviewId) {if(mode==='transport')throw Error('offline');return response({reviewId:'foreign',decision:'separate'});}
 return response(data.content.includes('道具')?split:[{quote:'歩いた。',kind:'action'}]);});
 const result=JSON.parse(await createGroundedAdviceProvider('local',undefined,post)(buildAdviceInput([day('道具を並べて、作業を始めたい。','2026-11-28'),day('歩いた。')])));
 expect(result.processingErrors).toHaveLength(1);expect(result.evidence.map((e:{quote:string})=>e.quote)).toEqual(['歩いた。']);
});
it.each(['道具を並べて、\n作業を始めたい。','道具を並べて、そのあと静かに作業を始めたい。'])('reviews the full intervening source: %s', async source => {
 const post=vi.fn<typeof fetch>(async (_url,options)=>{const data=JSON.parse(JSON.parse(options!.body as string).messages[1].content);return response(data.reviewId?{reviewId:data.reviewId,decision:'shared-wish'}:split);});
 expect((await createOllamaDailyExtractionProvider('local',undefined,post)(day(source)))[0]).toMatchObject({quote:source,kind:'wish'});
});
it('withholds quoted and nonadjacent scopes without an additional model call', async () => {
 for(const [source,items,reason] of [
  ['「整頓」と書いた札を片付けて、作業を始めたい。',[{quote:'「整頓」と書いた札を片付けて',kind:'action'},split[1]],'quoted_scope'],
  ['道具を並べて、風が吹き、作業を始めたい。',[split[0],{quote:'風が吹き',kind:'observation'},split[1]],'nonadjacent_scope'],
 ] as const){const post=vi.fn<typeof fetch>(async()=>response(items));const result=JSON.parse(await createGroundedAdviceProvider('local',undefined,post)(buildAdviceInput([day(source)])));
 expect(post).toHaveBeenCalledTimes(1);expect(result.evidence).toEqual([]);expect(result.reviewIssues[0].reason).toBe(reason);}
});
it('retains an earlier confirmed merge when a later pair fails', async () => {
 const source='道具を並べて、作業を始めたい。紙を切って、封筒を作りたい。';let n=0;
 const post=vi.fn<typeof fetch>(async(_url,options)=>{const data=JSON.parse(JSON.parse(options!.body as string).messages[1].content);return response(!data.reviewId?[...split,{quote:'紙を切って',kind:'action'},{quote:'封筒を作りたい。',kind:'wish'}]:{reviewId:data.reviewId,decision:++n===1?'shared-wish':'uncertain'});});
 const result=JSON.parse(await createGroundedAdviceProvider('local',undefined,post)(buildAdviceInput([day(source)])));
 expect(result.evidence.map((e:{quote:string;kind:string})=>[e.quote,e.kind])).toEqual([['道具を並べて、作業を始めたい。','wish']]);
});
it('caches only exact successful scope requests within a generation and clears them for the next generation', async () => {
 const post=vi.fn<typeof fetch>(async(_url,options)=>{const data=JSON.parse(JSON.parse(options!.body as string).messages[1].content);return response(data.reviewId?{reviewId:data.reviewId,decision:'shared-wish'}:split);});
 const provider=createGroundedAdviceProvider('local',undefined,post),input=buildAdviceInput([day('道具を並べて、作業を始めたい。','2026-11-28'),day('道具を並べて、作業を始めたい。')]);
 await provider(input);expect(post).toHaveBeenCalledTimes(3);await provider(input);expect(post).toHaveBeenCalledTimes(6);
});
it('returns partial JSON and explicit exit codes through the CLI', async () => {
 const {mkdtemp,writeFile,rm}=await import('node:fs/promises');const{tmpdir}=await import('node:os');const{join}=await import('node:path');const{spawnSync}=await import('node:child_process');
 const dir=await mkdtemp(join(tmpdir(),'mental-review-cli-'));
 try{
  const output=join(dir,'data');const{mkdir}=await import('node:fs/promises');await mkdir(join(output,'logs'),{recursive:true});
  await writeFile(join(output,'logs','2026-11-28.md'),'# 2026-11-28\n道具を並べて、作業を始めたい。\n');
  await writeFile(join(output,'logs','2026-11-29.md'),'# 2026-11-29\n歩いた。\n');
  const fixture=join(dir,'transport.mjs');await writeFile(fixture,`globalThis.fetch=async(url,options)=>{const data=JSON.parse(JSON.parse(options.body).messages[1].content);if(data.reviewId&&process.env.REVIEW_TEST_MODE==='offline')throw Error('offline');const value=data.reviewId?{reviewId:data.reviewId,decision:'uncertain'}:data.content.includes('道具')?${JSON.stringify(split)}:[{quote:'歩いた。',kind:'action'}];return new Response(JSON.stringify({done:true,done_reason:'stop',message:{content:JSON.stringify(value)}}));};`);
  for(const mode of ['uncertain','offline']){
   const result=spawnSync(process.execPath,['--import',fixture,'dist/index.js','--output-dir',output,'--advice','--advice-provider','ollama','--grounded-advice'],{encoding:'utf8',env:{...process.env,REVIEW_TEST_MODE:mode}});
   expect(result.status).toBe(mode==='offline'?1:2);const report=JSON.parse(result.stdout);expect(report.status).toBe('review-required');expect(report.evidence.map((e:{quote:string})=>e.quote)).toEqual(['歩いた。']);expect(report.processingErrors).toHaveLength(mode==='offline'?1:0);
  }
 }finally{await rm(dir,{recursive:true,force:true});}
});

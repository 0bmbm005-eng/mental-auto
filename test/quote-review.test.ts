import {it,expect,vi} from 'vitest';
import {candidatePipeline} from '../src/candidate-pipeline.js';
import {inspectQuote} from '../src/quote-review.js';
import {runCli} from '../src/index.js';
it('holds malformed quotes only when requested and preserves the original answer',async()=>{
 const source={caseId:'q',source:'「本文」と書かれた本。',target:{mentionId:'q:t',coreQuote:'本',start:9,end:10}};
 const candidates=[{candidateId:'a',quote:'「本文」と書かれた',start:0,end:9},{candidateId:'b',quote:'本文」と書かれた',start:1,end:9}];
 const post=vi.fn(async(request:any)=>{const b=JSON.parse(request.messages[1].content);return JSON.stringify({caseId:b.caseId,mentionId:b.target.mentionId,requestId:b.requestId,candidateId:'b'});});
 const dependencies={generate:async()=>[{caseId:'q',candidates}],post};
 const normal=await candidatePipeline([source],false,dependencies);
 expect(normal[0].status).toBe('selected');
 const held=await candidatePipeline([source],false,dependencies,{reviewQuoteSelection:true,reviewSelection:true});
 expect(held[0]).toMatchObject({status:'abstain',reviewRequired:true,reasonCode:'quote_delimiter_review',proposedSelection:{selectedQuote:'本文」と書かれた'},confirmationCandidates:[{candidateId:'a'}]});
 expect(held[0]).not.toHaveProperty('selection');expect(post).toHaveBeenCalledTimes(2);
});
it('detects nesting and documents legitimate partial-quote false positives',()=>{
 expect(inspectQuote('「（本文）」')).toEqual([]);expect(inspectQuote('「（本文」）').length).toBeGreaterThan(0);expect(inspectQuote('本文」')).toMatchObject([{kind:'unmatched-close'}]);expect(inspectQuote('😀」')[0].index).toBe(1);
});
it('requires modifier selection mode for the new CLI option',async()=>{
 await expect(runCli(['--review-quote-selection'])).rejects.toThrow('--review-quote-selection requires --select-modifiers');
});
it('offers only delimiter-only expansions, including a missing closing delimiter',async()=>{
 const {reviewQuote}=await import('../src/quote-review.js');
 const input={caseId:'x',source:'前の説明「本文」本',target:{mentionId:'x:t',coreQuote:'本',start:8,end:9},candidates:[{candidateId:'wide',quote:'前の説明「本文」',start:0,end:8},{candidateId:'balanced',quote:'「本文」',start:4,end:8},{candidateId:'open',quote:'「本文',start:4,end:7}]};
 const {bindPositionedSelection,parsePositionedSelection}=await import('../src/positional-selection.js');
 // Production ordering is by start and then end.
 input.candidates.sort((a,b)=>a.start-b.start||a.end-b.end);
 const b=bindPositionedSelection(input),selection=parsePositionedSelection(b,JSON.stringify({caseId:'x',mentionId:'x:t',candidateId:'open',requestId:b.requestId}));
 const result=reviewQuote(input,selection);
 expect(result.confirmationCandidates?.map(c=>c.candidateId)).toEqual(['balanced']);
 expect(result).toMatchObject({status:'abstain',proposedSelection:{end:7}});
});
it('requires review mode for intent and export flags',async()=>{
 await expect(runCli(['--partial-quote-intended'])).rejects.toThrow('require --review-quote-selection');
 await expect(runCli(['--quote-review-output'])).rejects.toThrow('Missing value');
 await expect(runCli(['--quote-review-output','report.json'])).rejects.toThrow('require --review-quote-selection');
});
it('exports an exclusive private report without replacing existing data',async()=>{
 const {mkdtemp,readFile,stat,rm}=await import('node:fs/promises');const {tmpdir}=await import('node:os');const {join}=await import('node:path');
 const {writeQuoteReviewReport}=await import('../src/quote-review-report.js');const dir=await mkdtemp(join(tmpdir(),'quote-report-'));
 try{const file=join(dir,'review.json');const data={partialQuoteIntended:true,status:'abstain',proposedSelection:'本文」'};await writeQuoteReviewReport(file,data);expect(JSON.parse(await readFile(file,'utf8'))).toEqual(data);expect((await stat(file)).mode&0o777).toBe(0o600);await expect(writeQuoteReviewReport(file,{})).rejects.toThrow();expect(JSON.parse(await readFile(file,'utf8'))).toEqual(data);}finally{await rm(dir,{recursive:true,force:true});}
});
it('validates case-specific intent without leaking intent to other cases',async()=>{
 const {resolveQuoteIntent}=await import('../src/quote-intent.js');const sources=[{caseId:'q1'},{caseId:'l1'}];
 expect([...resolveQuoteIntent(sources,false,['q1'])]).toEqual(['q1']);
 expect(resolveQuoteIntent(sources,false,['q1']).has('l1')).toBe(false);
 expect(()=>resolveQuoteIntent(sources,false,['missing'])).toThrow('Unknown');
 expect(()=>resolveQuoteIntent(sources,false,['q1','q1'])).toThrow('Duplicate');
 expect(()=>resolveQuoteIntent(sources,true,['q1'])).toThrow('either');
  await expect(runCli(['--partial-quote-case'])).rejects.toThrow('Missing value');
  await expect(runCli(['--partial-quote-case','q1'])).rejects.toThrow('require --review-quote-selection');
});
it('rejects duplicate output flags, missing parent directories, and existing output files before pipeline execution',async()=>{
  const {mkdtemp,writeFile,rm}=await import('node:fs/promises');const {tmpdir}=await import('node:os');const {join}=await import('node:path');
  const dir=await mkdtemp(join(tmpdir(),'quote-cli-'));
  try{
    const input=join(dir,'inputs.json');
    await writeFile(input,JSON.stringify([{caseId:'q1',source:'「本文」本',target:{mentionId:'q1:t',coreQuote:'本',start:4,end:5}}]),'utf8');
    await expect(runCli(['--select-modifiers',input,'--review-quote-selection','--quote-review-output',join(dir,'a.json'),'--quote-review-output',join(dir,'b.json')])).rejects.toThrow('Duplicate --quote-review-output');
    await expect(runCli(['--select-modifiers',input,'--review-quote-selection','--quote-review-output',join(dir,'missing-dir','report.json')])).rejects.toThrow('Review output directory does not exist');
    const existing=join(dir,'existing.json');
    await writeFile(existing,'{}','utf8');
    await expect(runCli(['--select-modifiers',input,'--review-quote-selection','--quote-review-output',existing])).rejects.toThrow('Review output already exists');
    await expect(runCli(['--select-modifiers',input,'--review-quote-selection','--partial-quote-intended','--partial-quote-case','q1'])).rejects.toThrow('either');
  }finally{await rm(dir,{recursive:true,force:true});}
});
it('preserves default candidate pipeline validation errors when quote intent options are not used',async()=>{
  const {mkdtemp,writeFile,rm}=await import('node:fs/promises');const {tmpdir}=await import('node:os');const {join}=await import('node:path');
  const dir=await mkdtemp(join(tmpdir(),'quote-default-'));
  try{
    const input=join(dir,'bad.json');
    await writeFile(input,JSON.stringify({notAnArray:true}),'utf8');
    await expect(runCli(['--select-modifiers',input])).rejects.toThrow('Expected at most 100 candidate sources');
  }finally{await rm(dir,{recursive:true,force:true});}
});

import {mkdtemp,writeFile,readFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {runInNewContext} from 'node:vm';
import {renderQuoteReviewPreviewHtml} from '../scripts/render-quote-review-preview.mjs';
const resumeReport=(status='selected',mode='executed',reviewRequired=false)=>({schemaVersion:1,mode,partialQuoteIntended:true,partialQuoteCases:['q'],sources:[{caseId:'q',source:'本文」'}],results:[{caseId:'q',status,reviewRequired,partialQuoteIntended:true,proposedSelection:{selectedQuote:'本文」'}}]});
async function withReport(value:unknown,check:(file:string)=>Promise<void>){const dir=await mkdtemp(join(tmpdir(),'resume-review-'));try{const file=join(dir,'report.json');await writeFile(file,typeof value==='string'?value:JSON.stringify(value));await check(file);}finally{await rm(dir,{recursive:true,force:true});}}
it.each([
 ['selected','executed',false,0],['abstain','executed',true,2],['preview','preview',false,2],['error','executed',false,1],['error','preview',true,1],['abstain','executed',false,0],
])('resumes %s / %s / hold %s with exit %s',async(status,mode,hold,code)=>{
 await withReport(resumeReport(status,mode,hold),async file=>{
  const before=await readFile(file,'utf8');const result=await runCli(['--resume-quote-review',file]);
  expect(result.groundedExitCode).toBe(code);const output=JSON.parse(result.adviceContent!);
  expect(output).toMatchObject({kind:'quote-review-resume',mode,summary:{total:1,pendingReview:hold?1:0,partialQuoteIntended:1,abstainWithoutReview:status==='abstain'&&!hold?1:0}});
  expect(output.pendingCases).toHaveLength(hold||status==='preview'?1:0);
  if(hold)expect(output.pendingCases[0]).toMatchObject({source:'本文」',reviewRequired:true,partialQuoteIntended:true,reasonCode:null});
  expect(result.adviceContent).not.toContain(file);expect(await readFile(file,'utf8')).toBe(before);
 });
});
it.each([{kind:'quote-review-preview'},{simulated:true}])('rejects trial marker %j',async marker=>{
 await withReport({...resumeReport(),...marker},async file=>{await expect(runCli(['--resume-quote-review',file])).rejects.toThrow('試用記録はCLI');});
});
it.each([
 '{', 'null','[]',JSON.stringify({...resumeReport(),schemaVersion:2}),
 JSON.stringify({...resumeReport(),mode:'approved'}),JSON.stringify({...resumeReport(),partialQuoteIntended:'yes'}),
 JSON.stringify({...resumeReport(),partialQuoteCases:['q','q']}),JSON.stringify({...resumeReport(),partialQuoteCases:['unknown']}),JSON.stringify({...resumeReport(),sources:[{caseId:'q',source:'a'},{caseId:'q',source:'b'}]}),
 JSON.stringify({...resumeReport(),results:[{caseId:'unknown',status:'selected'}]}),
 JSON.stringify({...resumeReport(),results:[{caseId:'q',status:'abstain',reviewRequired:true,reasonCode:123}]}),
 JSON.stringify({...resumeReport(),sources:null}),JSON.stringify({...resumeReport(),results:{}}),
])('rejects invalid resume input %#',async value=>{await withReport(value,async file=>{await expect(runCli(['--resume-quote-review',file])).rejects.toThrow();});});
it.each(['--stats','--advice','--safe-share','--import-mobile','--monthly-summary','--weekly-summary','--sync-mirrors','--select-modifiers','--memo','--date','--run-selection','--focus-selection','--review-selection','--review-quote-selection','--partial-quote-intended','--partial-quote-case','--quote-review-output','--diag-stdout','--output-dir','memo'])('rejects resume combined with %s',async option=>{
 await expect(runCli(['--resume-quote-review','report.json',option])).rejects.toThrow('cannot be combined');
 await expect(runCli([option,'--resume-quote-review','report.json'])).rejects.toThrow('cannot be combined');
});
it('rejects duplicate and missing resume arguments',async()=>{
 await expect(runCli(['--resume-quote-review'])).rejects.toThrow('Missing value');
 await expect(runCli(['--resume-quote-review','--stats'])).rejects.toThrow('Missing value');
 await expect(runCli(['--resume-quote-review','a','--resume-quote-review','b'])).rejects.toThrow('Duplicate');
});
it('preserves pending order and copies only report view fields without filesystem metadata',async()=>{
 const report=resumeReport('abstain','executed',true);Object.assign(report,{inputPath:'/Users/private/report.json'});
 report.sources.push({caseId:'b',source:'二番目'});report.results.push({...report.results[0],caseId:'b'});
 await withReport(report,async file=>{const result=JSON.parse((await runCli(['--resume-quote-review',file])).adviceContent!);expect(result.pendingCases.map((r:any)=>r.caseId)).toEqual(['q','b']);expect(JSON.stringify(result)).not.toContain('/Users/private');});
});
it('generated preview restores decisions atomically and rejects malformed trial files',async()=>{
 const html=renderQuoteReviewPreviewHtml([
  {id:'q1',title:'実際に欠落した引用',source:'「本文」と書かれた本。',quote:'本文」と書かれた',span:[1,9],candidates:[{quote:'「本文」と書かれた',span:[0,9]}],note:'開き記号（「）がありません。'},
  {id:'partial',title:'部分引用を残したい場合',source:'発言の末尾「明日は行く」を記録した。',quote:'明日は行く」',span:[7,13],candidates:[],note:'閉じ引用符を含む部分引用です。'},
  {id:'l1',title:'括弧の問題がない引用',source:'夕方、倉庫で長く使っていた脚立を物置に戻した。',quote:'倉庫で長く使っていた',span:[3,13],candidates:[],note:'括弧の不整合は検出されていません。'},
 ]);
 expect(html).toContain('保存済みJSONを読み込む');expect(html).toContain('load-status');
 const elements=new Map<string,any>();
 const element=()=>({textContent:'',checked:false,files:[],value:'',listeners:{} as Record<string,Function>,append(){},setAttribute(){},addEventListener(name:string,fn:Function){this.listeners[name]=fn;},click(){}});
 const document={getElementById(id:string){if(!elements.has(id))elements.set(id,element());return elements.get(id);},createElement:element};
 const context={document};
 runInNewContext(html.match(/<script>([\s\S]*?)<\/script>/)![1]+`;globalThis.api={restoreReport,decisions,cases};`,context);
 const api=(context as any).api;const saved={schemaVersion:1,kind:'quote-review-preview',simulated:true,cases:api.cases.map((c:any)=>({...c,decision:'keep',partialQuoteIntended:true}))};
 api.restoreReport(JSON.stringify(saved));expect(api.decisions.q1).toEqual({decision:'keep',partialQuoteIntended:true});
 const before=JSON.stringify(api.decisions);
 for(const bad of ['{',JSON.stringify({...saved,kind:'other'}),JSON.stringify({...saved,simulated:false}),JSON.stringify({...saved,cases:saved.cases.map((c:any,i:number)=>i===2?{...c,decision:'approve'}:c)}),JSON.stringify({...saved,cases:[]})]){
  expect(()=>api.restoreReport(bad)).toThrow();expect(JSON.stringify(api.decisions)).toBe(before);
 }
 const load=elements.get('load-file');load.files=[{text:async()=>'{'}];await load.listeners.change({target:load});expect(elements.get('load-status').textContent).toContain('現在の判断は保持');
 load.files=[{text:async()=>JSON.stringify(saved)}];await load.listeners.change({target:load});expect(elements.get('load-status').textContent).toContain('復元しました');
 const serialize=()=>JSON.stringify({schemaVersion:1,kind:'quote-review-preview',simulated:true,cases:api.cases.map((c:any)=>({...c,...api.decisions[c.id]}))},null,2);
 const fresh=JSON.stringify({schemaVersion:1,kind:'quote-review-preview',simulated:true,cases:api.cases.map((c:any)=>({...c,partialQuoteIntended:true,decision:'keep'}))},null,2);
 expect(serialize()).toBe(fresh);
});

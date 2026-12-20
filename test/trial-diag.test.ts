import { evidenceSourceCoverage } from '../src/evidence-boundaries.js';
import { it, expect, vi } from 'vitest';
import { randomUUID } from 'node:crypto';
import { readdir } from 'node:fs/promises';
import * as mirrors from '../src/mirrors.js';
import { classifySpanQuality, trialRowV4, diagnosticLineV4, summaryLineV4, trialRow, diagnosticLine, planBatches, circuit } from '../src/trial-diag.js';
import { runCli } from '../src/index.js';

const row = () => trialRow(randomUUID(),1,true);
it('computes v3 chunks and hit ratio including zero and missing counters',()=>{
  const r=row();
  expect(JSON.parse(diagnosticLine(r)).cache.cache_hit_ratio).toBe(0);
  r.input.prompt_tokens=513;
  expect(JSON.parse(diagnosticLine(r)).cache.cache_hit_ratio).toBeNull();
  r.cache.prompt_eval_cached_count=512;
  const d=JSON.parse(diagnosticLine(r));
  expect(d).toMatchObject({schema_version:'trial_diag_v3',batch_size:512,input:{prompt_chunks:2},cache:{cache_hit_ratio:512/513}});
  expect(Object.keys(d).sort()).toEqual('batch_size cache circuit_tripped_count error_code extraction generation high_ratio_streak input load_duration_ms model preloaded run_id sample_seq schema_version split_plan split_replay status sub_batch_seq sub_batch_total total_duration_ms'.split(' '));
  expect(()=>diagnosticLine({...r,input:{} as never})).toThrow();
});
it.each(['actor','raw','text','response','prompt','date','filename','path','unknown'])('rejects nested %s',key=>{
  const r=row(); Object.assign(r.extraction.is_self_counts,{[key]:'SECRET'});
  expect(()=>diagnosticLine(r)).toThrow(/^INVALID_DIAGNOSTIC$/);
});
it('rejects unknown reasons and untrusted free strings',()=>{
  const r=row();r.extraction.review_reason_codes=['SECRET' as never];
  expect(()=>diagnosticLine(r)).toThrow();
  expect(()=>diagnosticLine({...row(),model:'SECRET'})).toThrow();
});
it.each([true,false])('writes one compact anonymous line plus summary and no files on valid response %s',async valid=>{
  const base=process.cwd();
  const quote='「秘密」を読んだ。';
  try {
    vi.spyOn(mirrors,'readDailySources').mockResolvedValue([{date:'2026-01-01',content:quote}]);
    const before=await readdir(base);
    const stdout=vi.spyOn(process.stdout,'write').mockReturnValue(true);
    const stderr=vi.spyOn(process.stderr,'write').mockReturnValue(true);
    vi.stubGlobal('fetch',vi.fn(async(url,init)=>{
      if(String(url).endsWith('/ps')) return Response.json({models:[{name:'qwen3:14b-q4_K_M'}]});
      const gate=JSON.parse(init.body).format.properties?.actor;
      const content=gate ? (valid?JSON.stringify({actor:'SECRET',is_self:'implicit_self',completed:true}):'SECRET') : JSON.stringify([{quote,kind:'observation'}]);
      return Response.json({message:{content},done_reason:'stop',prompt_eval_count:600,prompt_eval_cached_count:300,eval_count:9});
    }));
    const result=await runCli(['--diag-stdout','--grounded-advice','--advice','--advice-provider','ollama','--output-dir',base]);
    expect(result.adviceContent).toBeNull();
    expect(stdout).toHaveBeenCalledTimes(2);
    expect(stderr).not.toHaveBeenCalled();
    const line=String(stdout.mock.calls[0][0]);
    expect(line).toBe(JSON.stringify(JSON.parse(line))+'\n');
    expect(line).not.toMatch(/SECRET|秘密|actor|2026-01-01/);
    expect(line).not.toContain(base);
    const metrics = JSON.parse(line);
    expect(metrics.extraction).toMatchObject({candidate_span_count:1,parsed_record_count:1,boundary_normalize_count:1,repair_pass_count:0});
    expect(metrics.generation.output_char_len).toBeGreaterThan(0);
    expect(metrics.generation.think_or_preamble_tokens_est).toBe(0);
    expect(JSON.parse(line)).toMatchObject({preloaded:true,status:valid?'review_required':'error',extraction:{action_count:valid?1:0,reading_gate_count:1}});
    expect(await readdir(base)).toEqual(before);
  } finally {vi.restoreAllMocks();vi.unstubAllGlobals();}
});
it('cannot combine diagnostics with a writing mode',async()=>{
  await expect(runCli(['--diag-stdout','--sync-mirrors'])).rejects.toThrow(/^DIAGNOSTIC_FAILED$/);
});

it.each([[0,'0'],[1,'1_2'],[2,'1_2'],[3,'3_5'],[5,'3_5'],[6,'6_plus'],[10,'6_plus']] as const)(
  'buckets %i gaps without division by zero',(count,bucket)=>{
    const r=row();
    r.extraction.unextracted_span_count=count;
    r.generation.eval_tokens=17;
    const d=JSON.parse(diagnosticLine(r));
    expect(d.extraction.span_bucket).toBe(bucket);
    expect(d.generation.tokens_per_span_ratio).toBe(17/Math.max(count,1));
  });
it.each([['stop',1024,false],['stop',1025,true],['length',3,true]] as const)(
  'validates overflow for %s and %i tokens',(stop,tokens,flag)=>{
    const r=row();
    r.generation.stop_reason=stop;
    r.generation.eval_tokens=tokens;
    r.extraction.unextracted_span_count=11;
    const d=JSON.parse(diagnosticLine(r));
    expect(d.extraction.needs_review).toBe(flag);
    expect(d.extraction.review_reason_codes.includes('GEN_OVERFLOW')).toBe(flag);
    expect(d.generation.stop_reason).toBe(stop);
  });
it('streams 15 synthetic rows followed by one first/warm summary without persistence',async()=>{
  const before=await readdir(process.cwd());
  try {
    const sources=Array.from({length:15},(_,i)=>({date:'2026-01-'+String(i+1).padStart(2,'0'),
      content:i<8?'朝食。\n昼食。\n夕食。\n休憩。':'散歩。'}));
    vi.spyOn(mirrors,'readDailySources').mockResolvedValue(sources);
    const stdout=vi.spyOn(process.stdout,'write').mockReturnValue(true);
    const stderr=vi.spyOn(process.stderr,'write').mockReturnValue(true);
    let n=0;
    vi.stubGlobal('fetch',vi.fn(async(url)=>{
      if(String(url).endsWith('/ps')) return Response.json({models:[{name:'qwen3:14b-q4_K_M'}]});
      return Response.json({message:{content:'[]'},done_reason:'stop',prompt_eval_count:100,
        prompt_eval_cached_count:n++===0?0:90,eval_count:2});
    }));
    await runCli(['--advice','--advice-provider','ollama','--grounded-advice','--diag-stdout','--diag-15']);
    expect(stderr).not.toHaveBeenCalled();
    expect(stdout).toHaveBeenCalledTimes(16);
    const lines=stdout.mock.calls.map(([line])=>JSON.parse(String(line)));
    const summary=lines.pop();
    expect(lines.every(d=>d.schema_version==='trial_diag_v3' && d.extraction.empty_span_count===1)).toBe(true);
    expect(summary).toMatchObject({first:{count:1,cache_hit_ratio:0},warm:{count:14,cache_hit_ratio:0.9},
      all:{count:15,high_gap_count:8,errors:0}});
    expect(await readdir(process.cwd())).toEqual(before);
  } finally {vi.restoreAllMocks();vi.unstubAllGlobals();}
});

it.each([[0,0],[3,3.3333]])('handles character ratios with %i tokens',(tokens,ratio)=>{
  const r=row();
  r.generation.output_char_len=10;
  r.generation.eval_tokens=tokens;
  expect(JSON.parse(diagnosticLine(r)).generation.chars_per_token).toBe(ratio);
});
it.each([
  [10,0,2,'NONE'],[1150,0,2,'REPAIR_HEAVY'],[1150,0,0,'DENSE_NO_MATCH'],
  [1150,0,1,'DENSE_NO_MATCH'],[1150,35,2,'REPAIR_HEAVY'],
  [1150,35,0,'HIGH_RATIO_PER_SPAN'],[1150,35,1,'HIGH_RATIO_PER_SPAN'],
  [1150,2,0,'HIGH_RATIO_PER_SPAN'],
] as const)('classifies %i tokens, %i records, %i passes',(tokens,parsed,passes,bucket)=>{
  const r=row();
  r.generation.eval_tokens=tokens;
  Object.assign(r.extraction,{parsed_record_count:parsed,boundary_normalize_count:1,repair_pass_count:passes,unextracted_span_count:10});
  expect(JSON.parse(diagnosticLine(r)).extraction.overflow_reason_bucket).toBe(bucket);
});
it('rejects unlisted overflow buckets before deriving a new one',()=>{
  const r=row();
  r.extraction.overflow_reason_bucket='BAD' as never;
  expect(()=>diagnosticLine(r)).toThrow(/^INVALID_DIAGNOSTIC$/);
});
it('rejects nested forbidden keys and fractional character counts',()=>{
  const r=row();
  r.generation.output_char_len=0.5;
  expect(()=>diagnosticLine(r)).toThrow(/^INVALID_DIAGNOSTIC$/);
  const bad=row();
  Object.assign(bad.extraction.is_self_counts,{raw:'SECRET'});
  expect(()=>diagnosticLine(bad)).toThrow(/^INVALID_DIAGNOSTIC$/);
});

it('requires a ratio strictly above 100, regardless of boundary passes',()=>{
  const r=row();
  r.generation.eval_tokens=1100;
  Object.assign(r.extraction,{parsed_record_count:35,boundary_normalize_count:2,unextracted_span_count:11});
  expect(JSON.parse(diagnosticLine(r)).extraction.overflow_reason_bucket).toBe('NONE');
});
it.each(['boundary_normalize_count','repair_pass_count'] as const)('validates %s as a nonnegative integer',key=>{
  for (const invalid of [-1,0.5,NaN,Infinity]) {
    const r=row();
    r.extraction[key]=invalid;
    expect(()=>diagnosticLine(r)).toThrow(/^INVALID_DIAGNOSTIC$/);
  }
});

it('plans ordered, contiguous batches against both constraints',()=>{
  expect(planBatches(36,2935).map(b=>[b.start,b.end])).toEqual([[0,18],[18,36]]);
  expect(planBatches(18,2500)).toHaveLength(1);
  expect(planBatches(17,2501)).toHaveLength(2);
  expect(planBatches(36,2935,12,2500)).toHaveLength(3);
  expect(planBatches(0,0)).toHaveLength(1);
  expect(()=>planBatches(1,2,0)).toThrow();
});
it('trips once per streak and resets at a normal sample or new run',()=>{
  const step=circuit();
  const states=[true,true,true,false,true,true].map(step);
  expect(states.map(x=>x.circuit_tripped_count)).toEqual([0,1,1,1,1,2]);
  expect(states.map(x=>x.high_ratio_streak)).toEqual([1,2,3,0,1,2]);
  expect(circuit()(true).circuit_tripped_count).toBe(0);
});
it.each([[100,1,false],[101,1,true],[355,0,false],[1024,0,false],[1025,0,true]])('handles overflow at %i tokens and %i gaps',(tokens,gaps,high)=>{
  const r=row();
  r.generation.eval_tokens=Number(tokens);
  r.extraction.unextracted_span_count=Number(gaps);
  r.extraction.parsed_record_count=2;
  const d=JSON.parse(diagnosticLine(r,circuit()));
  expect(d.extraction.needs_review).toBe(high);
  expect(d.extraction.review_reason_codes.includes('GEN_OVERFLOW')).toBe(high);
  expect(d.extraction.review_reason_codes.includes('HIGH_RATIO_PER_SPAN')).toBe(high);
});
it.each(['text','raw','response','prompt','actor','date','filename','path'])('refuses nested plan key %s',key=>{
  const r=row();
  r.split_plan=planBatches(36,2935);
  Object.assign(r.split_plan[1],{[key]:'SECRET'});
  expect(()=>diagnosticLine(r)).toThrow(/^INVALID_DIAGNOSTIC$/);
});
it.each([false,true])('preserves shadow counts and issues ordered replay only on opt-in %s',async split=>{
  const before=await readdir(process.cwd());
  const content=Array.from({length:36},(_,i)=>'🍎'+i+'番。').join('');
  try {
    vi.spyOn(mirrors,'readDailySources').mockResolvedValue([{date:'2026-01-01',content}]);
    const stdout=vi.spyOn(process.stdout,'write').mockReturnValue(true);
    const stderr=vi.spyOn(process.stderr,'write').mockReturnValue(true);
    let busy=false, prefix='', same=true, joined='', calls=0, parallel=false;
    vi.stubGlobal('fetch',vi.fn(async(url,init)=>{
      if(String(url).endsWith('/ps')) return Response.json({models:[]});
      parallel ||= busy;
      busy=true;
      const messages=JSON.parse(init.body).messages;
      const body=JSON.parse(messages[1].content).content;
      if (calls++===0) prefix=messages[0].content;
      else {same &&= prefix===messages[0].content; joined+=body;}
      await Promise.resolve();
      const items=body.match(/[^。]+。/gu).map((quote:string)=>({quote,kind:'action'}));
      busy=false;
      return Response.json({message:{content:JSON.stringify(items)},done_reason:'stop',
        prompt_eval_count:2935,eval_count:1150});
    }));
    await runCli(['--diag-stdout','--grounded-advice','--advice','--advice-provider','ollama',...(split?['--diag-split']:[])]);
    expect(stderr).not.toHaveBeenCalled();
    const lines=stdout.mock.calls.map(([line])=>JSON.parse(String(line)));
    const summary=lines.pop();
    expect(calls).toBe(split?3:1);
    expect(lines[0].split_plan).toHaveLength(2);
    expect(lines[0].extraction.action_count).toBe(36);
    expect(summary.all.actions).toBe(36);
    expect(parallel).toBe(false);
    expect(same && (!split || joined===content)).toBe(true);
    expect(JSON.stringify(lines).includes('🍎')).toBe(false);
    if (split) {
      expect(lines.slice(1).map(d=>d.sub_batch_seq)).toEqual([1,2]);
      expect(summary.replay).toMatchObject({actions:36,count:2,circuit_tripped_count:1});
    } else expect(summary.replay).toBeNull();
    expect(await readdir(process.cwd())).toEqual(before);
  } finally {vi.restoreAllMocks();vi.unstubAllGlobals();}
});
it('does not allow a guard timeout without explicit enforcement',async()=>{
  await expect(runCli(['--diag-stdout','--advice','--advice-provider','ollama','--grounded-advice',
    '--guard-timeout-ms','1'])).rejects.toThrow(/^DIAGNOSTIC_FAILED$/);
});
it('reports an enforced deadline without echoing the failure',async()=>{
  try {
    vi.spyOn(mirrors,'readDailySources').mockResolvedValue([{date:'2026-01-01',content:'散歩。'}]);
    const stdout=vi.spyOn(process.stdout,'write').mockReturnValue(true);
    const stderr=vi.spyOn(process.stderr,'write').mockReturnValue(true);
    vi.stubGlobal('fetch',vi.fn(async(url,init)=>{
      if(String(url).endsWith('/ps')) return Response.json({models:[]});
      await new Promise(resolve=>setTimeout(resolve,20));
      if (init.signal.aborted) throw new Error('SECRET');
      return Response.json({message:{content:'[]'},done_reason:'stop'});
    }));
    await runCli(['--diag-stdout','--advice','--advice-provider','ollama','--grounded-advice',
      '--guard-enforce-timeout','--guard-timeout-ms','1']);
    expect(stderr).not.toHaveBeenCalled();
    expect(stdout).toHaveBeenCalledTimes(2);
    expect(JSON.parse(String(stdout.mock.calls[0][0])).status).toBe('error');
    expect(JSON.stringify(stdout.mock.calls).includes('SECRET')).toBe(false);
  } finally {vi.restoreAllMocks();vi.unstubAllGlobals();}
});

it('rejects combining --diag-split and --diag-split-v2',async()=>{
  await expect(runCli(['--diag-stdout','--advice','--advice-provider','ollama','--grounded-advice',
    '--diag-split','--diag-split-v2'])).rejects.toThrow(/^DIAGNOSTIC_FAILED$/);
});

it('does not replay with --diag-split-v2 when span count is within trigger_count',async()=>{
  const before=await readdir(process.cwd());
  const content=Array.from({length:20},(_,i)=>'🍎'+i+'番。').join('');
  try {
    vi.spyOn(mirrors,'readDailySources').mockResolvedValue([{date:'2026-01-01',content}]);
    const stdout=vi.spyOn(process.stdout,'write').mockReturnValue(true);
    const stderr=vi.spyOn(process.stderr,'write').mockReturnValue(true);
    let calls=0;
    vi.stubGlobal('fetch',vi.fn(async(url,init)=>{
      if(String(url).endsWith('/ps')) return Response.json({models:[]});
      calls++;
      const body=JSON.parse(JSON.parse(init.body).messages[1].content).content;
      const items=body.match(/[^。]+。/gu).map((quote:string)=>({quote,kind:'action'}));
      return Response.json({message:{content:JSON.stringify(items)},done_reason:'stop',
        prompt_eval_count:1200,eval_count:400});
    }));
    await runCli(['--diag-stdout','--grounded-advice','--advice','--advice-provider','ollama','--diag-split-v2']);
    expect(stderr).not.toHaveBeenCalled();
    expect(calls).toBe(1);
    const lines=stdout.mock.calls.map(([line])=>JSON.parse(String(line)));
    const summary=lines.pop();
    expect(lines).toHaveLength(1);
    expect(lines[0].split_plan).toEqual([{sub_batch_seq:1,sub_batch_total:1,start:0,end:20}]);
    expect(summary.replay).toBeNull();
    expect(await readdir(process.cwd())).toEqual(before);
  } finally {vi.restoreAllMocks();vi.unstubAllGlobals();}
});

it('replays 35 spans along natural paragraph boundaries with --diag-split-v2 and excludes context leaks',async()=>{
  const before=await readdir(process.cwd());
  const sentences=Array.from({length:35},(_,i)=>`🍎${String(i+1).padStart(2,'0')}番。`);
  // Paragraph breaks after 13th and 25th spans -> v2 chunks of 13, 12, 10
  const content=[
    sentences.slice(0,13).join(''),
    sentences.slice(13,25).join(''),
    sentences.slice(25,35).join(''),
  ].join('\n\n');
  try {
    vi.spyOn(mirrors,'readDailySources').mockResolvedValue([{date:'2026-01-01',content}]);
    const stdout=vi.spyOn(process.stdout,'write').mockReturnValue(true);
    const stderr=vi.spyOn(process.stderr,'write').mockReturnValue(true);
    const seenBodies: string[]=[];
    vi.stubGlobal('fetch',vi.fn(async(url,init)=>{
      if(String(url).endsWith('/ps')) return Response.json({models:[]});
      const body: string=JSON.parse(JSON.parse(init.body).messages[1].content).content;
      seenBodies.push(body);
      // Extract EVERY sentence in body (including leaked context_spans)
      const items=(body.match(/🍎\d+番。/gu) ?? []).map((quote:string)=>({quote,kind:'action'}));
      return Response.json({message:{content:JSON.stringify(items)},done_reason:'stop',
        prompt_eval_count:1500,eval_count:500});
    }));
    await runCli(['--diag-stdout','--grounded-advice','--advice','--advice-provider','ollama','--diag-split-v2']);
    expect(stderr).not.toHaveBeenCalled();
    expect(seenBodies).toHaveLength(4); // 1 baseline + 3 v2 chunks
    // Chunk 2 includes span 13 as read-only context; Chunk 3 includes span 25 as read-only context
    expect(seenBodies[2].startsWith('🍎13番。')).toBe(true);
    expect(seenBodies[3].startsWith('🍎25番。')).toBe(true);
    const lines=stdout.mock.calls.map(([line])=>JSON.parse(String(line)));
    const summary=lines.pop();
    expect(lines[0].split_plan.map((p:{start:number;end:number})=>[p.start,p.end])).toEqual([[0,13],[13,25],[25,35]]);
    expect(lines.slice(1).map(d=>d.extraction.candidate_span_count)).toEqual([13,12,10]);
    expect(lines.slice(1).map(d=>d.extraction.action_count)).toEqual([13,12,10]);
    expect(lines.slice(1).map(d=>d.extraction.parsed_record_count)).toEqual([13,12,10]);
    expect(summary.replay).toMatchObject({count:3,parsed_records:35,actions:35,errors:0});
    expect(JSON.stringify(lines).includes('🍎')).toBe(false);
    expect(await readdir(process.cwd())).toEqual(before);
  } finally {vi.restoreAllMocks();vi.unstubAllGlobals();}
});

it('keeps other chunks when one --diag-split-v2 chunk fails',async()=>{
  const sentences=Array.from({length:35},(_,i)=>`🍎${String(i+1).padStart(2,'0')}番。`);
  const content=[
    sentences.slice(0,13).join(''),
    sentences.slice(13,25).join(''),
    sentences.slice(25,35).join(''),
  ].join('\n\n');
  try {
    vi.spyOn(mirrors,'readDailySources').mockResolvedValue([{date:'2026-01-01',content}]);
    const stdout=vi.spyOn(process.stdout,'write').mockReturnValue(true);
    const stderr=vi.spyOn(process.stderr,'write').mockReturnValue(true);
    let calls=0;
    vi.stubGlobal('fetch',vi.fn(async(url,init)=>{
      if(String(url).endsWith('/ps')) return Response.json({models:[]});
      const callNo=calls++;
      if (callNo === 2) return Response.json({message:{content:'NOT_JSON_SECRET'},done_reason:'stop',prompt_eval_count:500,eval_count:50});
      const body: string=JSON.parse(JSON.parse(init.body).messages[1].content).content;
      const items=(body.match(/🍎\d+番。/gu) ?? []).map((quote:string)=>({quote,kind:'action'}));
      return Response.json({message:{content:JSON.stringify(items)},done_reason:'stop',
        prompt_eval_count:1500,eval_count:80});
    }));
    await runCli(['--diag-stdout','--grounded-advice','--advice','--advice-provider','ollama','--diag-split-v2']);
    expect(stderr).not.toHaveBeenCalled();
    const lines=stdout.mock.calls.map(([line])=>JSON.parse(String(line)));
    const summary=lines.pop();
    expect(lines.slice(1).map(d=>d.status)).toEqual(['ok','error','ok']);
    expect(summary.replay).toMatchObject({count:3,actions:23,errors:1});
    expect(JSON.stringify(lines).includes('SECRET')).toBe(false);
  } finally {vi.restoreAllMocks();vi.unstubAllGlobals();}
});

const diagArgs=['--diag-stdout','--grounded-advice','--advice','--advice-provider','ollama'];
it('requires v2 replay for overflow filtering',async()=>{
  await expect(runCli(['--split-v2-only-on-overflow'])).rejects.toThrow(/^DIAGNOSTIC_FAILED$/);
  await expect(runCli([...diagArgs,'--split-v2-only-on-overflow'])).rejects.toThrow(/^DIAGNOSTIC_FAILED$/);
});

const zeroQuality = {
  punctuated_unextracted_span_count: 0,
  unpunctuated_unextracted_span_count: 0,
  action_signal_omitted_count: 0,
  action_signal_non_action_count: 0,
};

it('matches a partial quote across both sentence boundaries by source overlap', () => {
  const log = { date: '2026-01-01', content: '今日は本を読んだ。感想を書いた。' };
  for (const kind of ['action', 'observation'] as const) {
    const evidence = [{ id: '1', date: log.date, quote: '本を読んだ。感想', kind }];
    const { units } = evidenceSourceCoverage(log, evidence);
    expect(classifySpanQuality(units, evidence, log.content)).toMatchObject({
      action_signal_omitted_count: 0,
      action_signal_non_action_count: kind === 'action' ? 0 : 2,
    });
  }
});

it('counts gaps by unit ending and distinguishes omitted signals from covered signals',()=>{
  const gap={quote:'a',start:0,end:1};
  const units=[{quote:'本を読んだ！  ',gaps:[gap,gap]},{quote:'メモ',gaps:[gap]}];
  const observation={quote:'本',kind:'observation' as const,id:'1',date:'2026-01-01'};
  const action={...observation,quote:'昨日、本を読んだ！',kind:'action' as const};
  const gaps={...zeroQuality,punctuated_unextracted_span_count:2,unpunctuated_unextracted_span_count:1};
  expect(classifySpanQuality(units,[])).toEqual({...gaps,action_signal_omitted_count:1});
  expect(classifySpanQuality(units,[observation])).toEqual({...gaps,action_signal_non_action_count:1});
  expect(classifySpanQuality(units,[observation,action])).toEqual(gaps);
  const row=trialRowV4(randomUUID(),1,true);
  Object.assign(row.extraction,classifySpanQuality(units,[]));
  const next=trialRowV4(row.run_id,2,true);
  Object.assign(next.extraction,classifySpanQuality(units,[observation]));
  expect(JSON.parse(summaryLineV4([row,next])).all).toMatchObject({
    punctuated_unextracted_span_count:4,unpunctuated_unextracted_span_count:2,
    action_signal_omitted_count:1,action_signal_non_action_count:1,
  });
});

it('measures mixed gaps in v4 diagnostics',async()=>{
  try {
    vi.spyOn(mirrors,'readDailySources').mockResolvedValue([{date:'2026-01-01',content:'本を読んだ。新しく買った。\nメモ'}]);
    const stdout=vi.spyOn(process.stdout,'write').mockReturnValue(true);
    vi.stubGlobal('fetch',vi.fn(async url=>Response.json(String(url).endsWith('/ps') ? {models:[]} :
      {message:{content:JSON.stringify([{quote:'本を読んだ。',kind:'observation'}])},done_reason:'stop',prompt_eval_count:50,eval_count:10})));
    await runCli([...diagArgs,'--diag-v4']);
    const x=JSON.parse(String(stdout.mock.calls[0][0])).extraction;
    expect(x).toMatchObject({punctuated_unextracted_span_count:1,unpunctuated_unextracted_span_count:1,
      action_signal_omitted_count:1,action_signal_non_action_count:1});
    expect(x.punctuated_unextracted_span_count+x.unpunctuated_unextracted_span_count).toBe(x.unextracted_span_count);
  } finally {vi.restoreAllMocks();vi.unstubAllGlobals();}
});

it('adds only the declared v4 counters and computes candidate ratios',()=>{
  const r=trialRowV4(randomUUID(),1,true);
  const base=trialRow(r.run_id,1,true);
  expect(r).toStrictEqual({...base,schema_version:'trial_diag_v4',
    generation:{...base.generation,tokens_per_candidate_span:0},
    extraction:{...base.extraction,...zeroQuality,v2_dropped_duplicates:0,v2_quarantined_span_count:0}});
  r.generation.eval_tokens=80;
  expect(JSON.parse(diagnosticLineV4(r)).generation.tokens_per_candidate_span).toBe(80);
  r.extraction.candidate_span_count=3;
  expect(JSON.parse(diagnosticLineV4(r)).generation.tokens_per_candidate_span).toBe(26.6667);
  expect(()=>diagnosticLine(r)).toThrow();
  for(const key of ['text','raw','response','prompt','actor','date','filename','path','span_id']){
    expect(()=>diagnosticLineV4({...r,input:{...r.input,[key]:'SECRET'}})).toThrow();
  }
  for(const key of [...Object.keys(zeroQuality),'v2_dropped_duplicates','v2_quarantined_span_count']){
    for(const value of [-1,0.5,NaN,Infinity,2**53]){
      const bad={...r,extraction:{...r.extraction,[key]:value}};
      expect(()=>diagnosticLineV4(bad)).toThrow();
      expect(()=>summaryLineV4([bad])).toThrow();
    }
  }
});

it.each([
  {tokens:80,v4:false,expected:0},
  {tokens:1150,v4:false,expected:3},
  {tokens:80,v4:true,expected:3},
])('measures 35 spans with $tokens tokens and v4=$v4',async({tokens,v4,expected})=>{
  const before=await readdir(process.cwd());
  const sentences=Array.from({length:35},(_,i)=>`🍎${String(i+1).padStart(2,'0')}番。`);
  const content=[
    sentences.slice(0,13).join(''),
    sentences.slice(13,25).join(''),
    sentences.slice(25,35).join(''),
  ].join('\n\n');
  try {
    vi.spyOn(mirrors,'readDailySources').mockResolvedValue([{date:'2026-01-01',content}]);
    const stdout=vi.spyOn(process.stdout,'write').mockReturnValue(true);
    const stderr=vi.spyOn(process.stderr,'write').mockReturnValue(true);
    let calls=0;
    vi.stubGlobal('fetch',vi.fn(async(url,init)=>{
      if(String(url).endsWith('/ps')) return Response.json({models:[]});
      const callNo=calls++;
      if (v4 && callNo === 2) return Response.json({message:{content:'NOT_JSON_SECRET'},done_reason:'stop',prompt_eval_count:500,eval_count:50});
      const body: string=JSON.parse(JSON.parse(init.body).messages[1].content).content;
      const items=(body.match(/🍎\d+番。/gu) ?? []).map((quote:string)=>({quote,kind:'action'}));
      if (v4 && callNo===3) items.push({quote:'🍎26',kind:'action'});
      return Response.json({message:{content:JSON.stringify(items)},done_reason:'stop',
        prompt_eval_count:1500,eval_count:tokens});
    }));
    await runCli([...diagArgs,'--diag-split-v2',v4?'--diag-v4':'--split-v2-only-on-overflow']);
    expect(stderr).not.toHaveBeenCalled();
    expect(calls).toBe(1+expected);
    const lines=stdout.mock.calls.map(([line])=>JSON.parse(String(line)));
    expect(JSON.stringify(lines)).not.toMatch(/SECRET|🍎|2026-01-01|span_id|filename|messages/);
    const summary=lines.pop();
    const version=v4?'trial_diag_v4':'trial_diag_v3';
    expect(summary.schema_version).toBe(version+'_summary');
    expect(lines.map(r=>r.schema_version)).toEqual(Array(1+expected).fill(version));
    expect(lines[0].extraction.unextracted_span_count).toBe(0);
    if (!expected) expect(summary.replay).toBeNull();
    else expect(summary.replay.count).toBe(3);
    if(v4){
      expect(lines.map(r=>r.extraction.v2_quarantined_span_count)).toEqual([0,0,12,0]);
      expect(lines.map(r=>r.extraction.v2_dropped_duplicates)).toEqual([0,0,0,1]);
      expect(summary.replay).toMatchObject({errors:1,v2_quarantined_span_count:12,v2_dropped_duplicates:1});
      expect(lines[0].generation.tokens_per_candidate_span).toBe(2.2857);
    }
    expect(await readdir(process.cwd())).toEqual(before);
  } finally {vi.restoreAllMocks();vi.unstubAllGlobals();}
});

it.each(['length','error','stop'])('checks v2 replay and multi-span coverage after %s', async stop => {
  const sentences = Array.from({length:35},(_,i)=>`🍎${i+1}番。`);
  const parts = [sentences.slice(0,13),sentences.slice(13,25),sentences.slice(25)].map(part=>part.join(''));
  try {
    vi.spyOn(mirrors,'readDailySources').mockResolvedValue([{date:'2026-01-01',content:parts.join('\n\n')}]);
    const stdout = vi.spyOn(process.stdout,'write').mockReturnValue(true);
    let calls = 0;
    vi.stubGlobal('fetch',vi.fn(async url=>{
      if (String(url).endsWith('/ps')) return Response.json({models:[]});
      const call = calls++;
      const items = call ? [{quote:parts[call-1],kind:'action'}] : [];
      return Response.json({message:{content:JSON.stringify(items)},done_reason:call?'stop':stop,
        prompt_eval_count:1500,eval_count:80});
    }));
    await runCli([...diagArgs,'--diag-split-v2','--diag-v4',...(stop==='stop'?[]:['--split-v2-only-on-overflow'])]);
    const lines = stdout.mock.calls.map(([line])=>JSON.parse(String(line)));
    expect(lines[0].generation.stop_reason).toBe(stop);
    const summary = lines.pop();
    expect(calls).toBe(stop==='error'?1:4);
    if (stop==='error') expect(summary.replay).toBeNull();
    else expect(summary.replay).toMatchObject({count:3,parsed_records:3,actions:3,errors:0,v2_quarantined_span_count:0});
  } finally {vi.restoreAllMocks();vi.unstubAllGlobals();}
});

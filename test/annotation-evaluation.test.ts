import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { evaluateAnnotationPacket, scoreAnnotationEvaluation } from '../src/annotation-evaluation.js';
import type { EvaluationTraffic } from '../src/ollama-evaluation-log.js';

const inputs = [
  { caseId: 'a', source: '昨日届いた箱', target: { mentionId: 'box', coreQuote: '箱', start: 5, end: 6 } },
  { caseId: 'b', source: '袋を置いた。', target: { mentionId: 'bag', coreQuote: '袋', start: 0, end: 1 } },
];
const packet = JSON.stringify({ cases: inputs });
const humanReview = { schemaVersion: 1, sourceSha256: createHash('sha256').update(packet).digest('hex'),
  annotator: { id: 'test-human', kind: 'human', method: 'blind-review', independenceDeclared: true },
  items: [{ caseId: 'a', decision: 'annotated', spans: [{ quote: '昨日届いた', start: 0, end: 5 }], note: '' },
    { caseId: 'b', decision: 'not-relative-clause', spans: [], note: 'テスト用注釈' }] };
const generate = async () => [
  { caseId: 'a', candidates: [{ candidateId: 'c1', quote: '昨日届いた', start: 0, end: 5 }] },
  { caseId: 'b', candidates: [] },
];
const post = vi.fn(async (request: any) => {
  const bound = JSON.parse(request.messages[1].content);
  return JSON.stringify({ caseId: bound.caseId, mentionId: bound.target.mentionId, candidateId: 'c1', requestId: bound.requestId });
});
const traffic = (): EvaluationTraffic => {
  const audit: unknown[] = [];
  return { audit,
    preflight: vi.fn(async () => { audit.push({ phase: 'preflight', recent: [] }); return null; }),
    check: vi.fn(async expectedChats => {
      audit.push({ phase: 'checkpoint', expectedChats, events: Array.from({ length: expectedChats }, () => ({ method: 'POST', path: '/api/chat', status: 200 })) });
      return null;
    }),
  };
};
const roots: string[] = [];
const directory = async () => { const root = await mkdtemp(join(tmpdir(), 'evaluation-test-')); roots.push(root); return join(root, 'new-run'); };
afterEach(async () => { post.mockClear(); await Promise.all(roots.splice(0).map(root => rm(root, { recursive: true, force: true }))); });

describe('preserved annotation evaluation', () => {
  it('blocks before generation and model calls when preflight finds competing traffic', async () => {
    const monitor = traffic(); monitor.preflight = async () => 'busy';
    const gen = vi.fn(generate), dir = await directory();
    const result = await evaluateAnnotationPacket(packet, dir, { run: true, traffic: monitor, generate: gen, post });
    expect(result).toMatchObject({ status: 'blocked', completed: 0, validForScoring: false });
    expect(gen).not.toHaveBeenCalled(); expect(post).not.toHaveBeenCalled();
    expect(JSON.parse(await readFile(join(dir, 'manifest.json'), 'utf8')).reason).toBe('busy');
    await expect(scoreAnnotationEvaluation(dir, humanReview)).rejects.toThrow('incomplete or invalid');
  });
  it('previews without traffic access or model calls and refuses overwriting evidence', async () => {
    const dir = await directory();
    expect(await evaluateAnnotationPacket(packet, dir, { generate, post })).toMatchObject({ status: 'preview', completed: 0 });
    expect(post).not.toHaveBeenCalled();
    const original = await readFile(join(dir, 'packet.json'), 'utf8');
    await expect(evaluateAnnotationPacket(packet, dir, { generate, post })).rejects.toThrow();
    expect(await readFile(join(dir, 'packet.json'), 'utf8')).toBe(original);
  });
  it('runs three trials with unchanged settings and persists every native response and abstention', async () => {
    const dir = await directory(), monitor = traffic();
    const result = await evaluateAnnotationPacket(packet, dir, { run: true, traffic: monitor, generate, post });
    expect(result).toMatchObject({ status: 'completed', completed: 6, validForScoring: true, transport: 'injected' });
    expect(post).toHaveBeenCalledTimes(3);
    for (const [request] of post.mock.calls) {
      expect(request).toMatchObject({ model: 'qwen3:14b-q4_K_M', think: true, stream: false,
        options: { temperature: 0, seed: 42, num_predict: 4096 } });
      expect(JSON.parse(request.messages[1].content).source).toBe(inputs[0].source);
      expect(request.messages[1].content).not.toContain('annotator');
    }
    for (let trial = 1; trial <= 3; trial++) {
      const rows = JSON.parse(await readFile(join(dir, `trial-${trial}.json`), 'utf8'));
      expect(rows.map((r: any) => r.status)).toEqual(['selected', 'abstain']);
      expect(JSON.parse(await readFile(join(dir, `trial-${trial}-case-001.json`), 'utf8'))).toEqual([rows[0]]);
    }
    expect(vi.mocked(monitor.check).mock.calls.flat()).toEqual([0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0]);
    expect((await scoreAnnotationEvaluation(dir, humanReview)).summary).toMatchObject({ cases: 2, determinate: 1,
      passedAllThree: 1, matchedTrials: 3, determinateTrials: 3, abstainedTrials: 3 });
  });
  it('preserves the completed response then invalidates and stops on overlap', async () => {
    const dir = await directory(), monitor = traffic();
    monitor.check = vi.fn(async expected => expected === 1 ? 'foreign API request' : null);
    const result = await evaluateAnnotationPacket(packet, dir, { run: true, traffic: monitor, generate, post });
    expect(result).toMatchObject({ status: 'invalid', completed: 1, validForScoring: false });
    expect(post).toHaveBeenCalledTimes(1);
    expect(JSON.parse(await readFile(join(dir, 'trial-1-case-001.json'), 'utf8'))[0].status).toBe('selected');
  });
  it('keeps results after a subsequent request error and stops without retries', async () => {
    const dir = await directory();
    const failure = vi.fn().mockImplementationOnce(post).mockRejectedValue(new Error('offline'));
    const result = await evaluateAnnotationPacket(packet, dir, { run: true, traffic: traffic(), generate, post: failure });
    expect(result).toMatchObject({ status: 'failed', completed: 3, validForScoring: false });
    expect(JSON.parse(await readFile(join(dir, 'trial-2-case-001.json'), 'utf8'))[0]).toMatchObject({ status: 'error', error: 'Error: offline' });
    expect(failure).toHaveBeenCalledTimes(2);
  });
  it('validates the complete batch before sending any model requests', async () => {
    const bad = async () => [{ caseId: 'a', candidates: [] }, { caseId: 'wrong', candidates: [] }];
    const result = await evaluateAnnotationPacket(packet, await directory(), { run: true, traffic: traffic(), generate: bad, post });
    expect(result.status).toBe('failed'); expect(post).not.toHaveBeenCalled();
  });
  it('retains an invalid original model response for diagnosis instead of losing it on parse failure', async () => {
    const dir = await directory();
    const result = await evaluateAnnotationPacket(packet, dir, { run: true, traffic: traffic(), generate, post: async () => '{broken' });
    expect(result).toMatchObject({ status: 'failed', completed: 1, validForScoring: false });
    expect(JSON.parse(await readFile(join(dir, 'trial-1-case-001.json'), 'utf8'))[0]).toMatchObject({ status: 'error', response: '{broken' });
  });
  it('rejects altered journals and frozen generation settings before scoring', async () => {
    const dir = await directory();
    await evaluateAnnotationPacket(packet, dir, { run: true, traffic: traffic(), generate, post });
    const path = join(dir, 'trial-1-case-001.json');
    const original = await readFile(path, 'utf8'); await writeFile(path, '[]');
    await expect(scoreAnnotationEvaluation(dir, humanReview)).rejects.toThrow('journal');
    await writeFile(path, original);
    const previewPath = join(dir, 'preview.json');
    const preview = JSON.parse(await readFile(previewPath, 'utf8')); preview[0].request.options.temperature = 1;
    await writeFile(previewPath, JSON.stringify(preview));
    await expect(scoreAnnotationEvaluation(dir, humanReview)).rejects.toThrow('frozen preview');
  });
  it('refuses a run whose stored traffic audit contains another API route', async () => {
    const dir = await directory();
    await evaluateAnnotationPacket(packet, dir, { run: true, traffic: traffic(), generate, post });
    const path = join(dir, 'traffic.json');
    const audit = JSON.parse(await readFile(path, 'utf8')); audit[2].events[0].path = '/api/codex/v1/responses';
    await writeFile(path, JSON.stringify(audit));
    await expect(scoreAnnotationEvaluation(dir, humanReview)).rejects.toThrow('Traffic audit');
  });
  it('accepts correlated cloud forwarding but refuses reused evidence or a rewritten local route', async () => {
    const dir = await directory();
    await evaluateAnnotationPacket(packet, dir, { run: true, traffic: traffic(), generate, post });
    const path = join(dir, 'traffic.json');
    const audit = JSON.parse(await readFile(path, 'utf8'));
    const server = { time: 1796007600000, method: 'POST', path: '/api/codex/v1/responses', status: 200, durationMs: 2150 };
    audit[0].forwarded = [{ server, proxy: { ...server, path: '/v1/responses', route: 'chatgpt', model: 'gpt-6.1-sol', result: 'canceled' } }];
    await writeFile(path, JSON.stringify(audit));
    expect((await scoreAnnotationEvaluation(dir, humanReview)).summary.passedAllThree).toBe(1);
    const proxy = audit[0].forwarded[0].proxy;
    // Reordered properties still identify the same consumed forwarding record.
    audit[1].forwarded = [{ server, proxy: { result: proxy.result, model: proxy.model, route: proxy.route,
      durationMs: proxy.durationMs, status: proxy.status, path: proxy.path, method: proxy.method, time: proxy.time } }];
    await writeFile(path, JSON.stringify(audit));
    await expect(scoreAnnotationEvaluation(dir, humanReview)).rejects.toThrow('Reused cloud forwarding');
    delete audit[1].forwarded;
    audit[0].forwarded[0].proxy.route = 'ollama'; await writeFile(path, JSON.stringify(audit));
    await expect(scoreAnnotationEvaluation(dir, humanReview)).rejects.toThrow('Unverified cloud forwarding');
  });
});

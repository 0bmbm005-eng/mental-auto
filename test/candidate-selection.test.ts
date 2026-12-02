import { readFileSync } from 'node:fs';
import { describe, it, expect } from 'vitest';
import { parseSelection, selectCandidates, validateSelectionInput, type SelectionRequest } from '../src/candidate-selection.js';
const fixture = (name: string) => JSON.parse(readFileSync(new URL(`./fixtures/candidate-selection/${name}.json`, import.meta.url), 'utf8'));
const requests: Record<string, SelectionRequest> = fixture('requests');
const gold = fixture('expected');
const reply = (id: string) => JSON.stringify({ mentionId: gold[id].mentionId, selectedQuote: gold[id].expectedQuote });
describe('development candidate selection', () => {
  it('validates all eight frozen cases and exact codepoint spans', () => {
    expect(Object.keys(requests)).toHaveLength(8);
    for (const [id, request] of Object.entries(requests)) {
      validateSelectionInput(request);
      expect(parseSelection(request, reply(id))).toMatchObject({
        selectedQuote: gold[id].expectedQuote, start: gold[id].expectedSpan[0],
        end: gold[id].expectedSpan[1], rank: gold[id].expectedRank ?? gold[id].selectedIndexOneBased,
      });
    }
  });
  it('rejects wrong IDs, extra fields and non-candidates', () => {
    for (const value of [{ mentionId: 'wrong', selectedQuote: '青い' },
      { mentionId: 'r001', selectedQuote: '赤い' },
      { mentionId: 'r001', selectedQuote: '青い', extra: true }])
      expect(() => parseSelection(requests.R, JSON.stringify(value))).toThrow();
  });
  it('uses codepoints, and rejects ambiguous occurrences before sending', async () => {
    const r = structuredClone(requests.R);
    const input = JSON.parse(r.messages[1].content);
    input.quote = '😀青い袋'; input.nounMentions = [{ mentionId: 'r001', coreQuote: '袋', start: 3, end: 4 }];
    r.messages[1].content = JSON.stringify(input);
    expect(parseSelection(r, reply('R')).start).toBe(1);
    input.quote += '青い'; r.messages[1].content = JSON.stringify(input);
    let sent = false;
    await expect(selectCandidates([r], 1, async () => { sent = true; return ''; })).rejects.toThrow();
    expect(sent).toBe(false);
  });
  it('keeps pair barriers, input order and isolated failures without retries', async () => {
    const ids = ['L', 'M', 'V', 'I'];
    const pending = new Map<string, (s: string) => void>();
    const sent: string[] = [];
    const task = selectCandidates(ids.map(id => requests[id]), 2, request => {
      const id = JSON.parse(request.messages[1].content).sourceId;
      sent.push(id);
      return new Promise(resolve => pending.set(id, resolve));
    });
    expect(sent).toEqual(['L', 'M']);
    pending.get('M')!(reply('M')); await Promise.resolve();
    expect(sent).toEqual(['L', 'M']);
    pending.get('L')!('invalid');
    while (!pending.has('vase-unseen')) await Promise.resolve();
    expect(sent).toEqual(['L', 'M', 'vase-unseen', 'I']);
    pending.get('I')!(reply('I')); pending.get('vase-unseen')!(reply('V'));
    const results = await task;
    expect(results.map(r => r.caseId)).toEqual(['L', 'M', 'vase-unseen', 'I']);
    expect(results.map(r => r.ok)).toEqual([false, true, true, true]);
  });
  it('sends identical requests in sequential and paired modes', async () => {
    const seen: string[][] = [];
    for (const concurrency of [1, 2] as const) {
      const bodies: string[] = []; seen.push(bodies);
      const result = await selectCandidates(Object.values(requests), concurrency, async request => {
        bodies.push(JSON.stringify(request));
        const sourceId = JSON.parse(request.messages[1].content).sourceId;
        return reply(sourceId === 'vase-unseen' ? 'V' : sourceId);
      });
      expect(result.every(r => r.ok)).toBe(true);
    }
    expect(seen[0]).toEqual(seen[1]);
  });
});
it('waits for both requests, preserves order, and contains failures without retry', async () => {
  const sent: string[] = [];
  const pending = new Map<string, { resolve: (s: string) => void; reject: (e: Error) => void }>();
  const task = selectCandidates(Object.values(requests).slice(0, 4), 2, request => {
    const id = JSON.parse(request.messages.find(m => m.role === 'user')!.content).sourceId;
    sent.push(id);
    return new Promise<string>((resolve, reject) => pending.set(id, { resolve, reject }));
  });
  expect(sent).toEqual(['L', 'M']);
  pending.get('M')!.resolve(JSON.stringify({ mentionId: 'c002', selectedQuote: 'そのあと使った' }));
  await Promise.resolve(); await Promise.resolve();
  expect(sent).toEqual(['L', 'M']);
  pending.get('L')!.reject(new Error('timeout'));
  while (sent.length < 4) await Promise.resolve();
  pending.get('I')!.resolve(JSON.stringify({ mentionId: 'c006', selectedQuote: '昨日台所にあった' }));
  pending.get('vase-unseen')!.resolve(JSON.stringify({ mentionId: 'v001', selectedQuote: '昨日窓辺にあった' }));
  const result = await task;
  expect(result.map(r => r.caseId)).toEqual(['L', 'M', 'vase-unseen', 'I']);
  expect(result.map(r => r.ok)).toEqual([false, true, true, true]);
  expect(sent).toHaveLength(4);
});
it('uses code points and rejects ambiguous candidates before sending', async () => {
  const request = structuredClone(requests.R);
  const user = request.messages.find(m => m.role === 'user')!;
  const input = JSON.parse(user.content);
  input.quote = '😀青い袋'; input.nounMentions[0].start = 3; input.nounMentions[0].end = 4;
  user.content = JSON.stringify(input);
  expect(parseSelection(request, JSON.stringify({ mentionId: 'r001', selectedQuote: '青い' }))).toMatchObject({ start: 1, end: 3 });
  input.quote = '青い袋と青い袋'; input.nounMentions[0].start = 2; input.nounMentions[0].end = 3;
  user.content = JSON.stringify(input);
  expect(() => validateSelectionInput(request)).toThrow('unambiguous');
});

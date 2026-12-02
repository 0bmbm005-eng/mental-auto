import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindPositionedSelection, parsePositionedSelection, positionedSelectionSchema, type PositionedInput } from '../src/positional-selection.js';
const fixtures = JSON.parse(readFileSync(new URL('./fixtures/candidate-selection/positioned.json', import.meta.url), 'utf8'));
const repeated: PositionedInput = {
  caseId: 'repeat', source: '😀青い袋と青い袋',
  target: { mentionId: 'second', coreQuote: '袋', start: 7, end: 8 },
  candidates: [{ candidateId: 'first', quote: '青い', start: 1, end: 3 }, { candidateId: 'second', quote: '青い', start: 5, end: 7 }],
};
const reply = (r: ReturnType<typeof bindPositionedSelection>, candidateId = 'second') => JSON.stringify({ caseId: r.caseId, mentionId: r.target.mentionId, requestId: r.requestId, candidateId });
describe('position-id-v2 protocol', () => {
  it('replays 12 real responses and matches Python identities and codepoint positions', () => {
    for (const { request, content, expected } of fixtures) {
      const { requestId, ...input } = request;
      const before = structuredClone(input);
      const bound = bindPositionedSelection(input);
      expect(bound.requestId).toBe(requestId);
      expect(parsePositionedSelection(bound, content)).toEqual(expected);
      expect(input).toEqual(before);
    }
  });
  it('distinguishes identical quotes by position after an astral codepoint', () => {
    const r = bindPositionedSelection(repeated);
    expect(parsePositionedSelection(r, reply(r))).toMatchObject({ selectedQuote: '青い', start: 5, end: 7, rank: 2 });
    expect(parsePositionedSelection(r, reply(r, 'first')).start).toBe(1);
  });
  it('rejects stale responses after source or candidate identity changes', () => {
    const r = bindPositionedSelection(repeated);
    const other = structuredClone(repeated); other.source += '。';
    expect(() => parsePositionedSelection(bindPositionedSelection(other), reply(r))).toThrow('identity');
    other.source = repeated.source; other.candidates[1].candidateId = 'renamed';
    expect(() => parsePositionedSelection(bindPositionedSelection(other), reply(r))).toThrow('identity');
    r.candidates[1].quote = 'wrong';
    expect(() => parsePositionedSelection(r, reply(r))).toThrow();
  });
  it('rejects wrong case, target, extra fields and unknown candidate', () => {
    const r = bindPositionedSelection(repeated); const value = JSON.parse(reply(r));
    for (const bad of [{ ...value, caseId: 'other' }, { ...value, mentionId: 'other' }, { ...value, extra: true }, { ...value, candidateId: 'other' }])
      expect(() => parsePositionedSelection(r, JSON.stringify(bad))).toThrow();
    expect(() => parsePositionedSelection(r, reply(r).replace('{', '{"candidateId":"first",'))).toThrow('Duplicate');
    expect(() => parsePositionedSelection(r, reply(r).replace('{', '{"candidate\\u0049d":"first",'))).toThrow('Duplicate');
  });
  it('rejects invalid positions, order, duplicate IDs and candidate overflow', () => {
    for (const mutate of [
      (v: PositionedInput) => { v.candidates[0].start = 0; },
      (v: PositionedInput) => { v.candidates.reverse(); },
      (v: PositionedInput) => { v.candidates[1].candidateId = 'first'; },
      (v: PositionedInput) => { v.candidates = Array(9).fill(v.candidates[0]); },
      (v: PositionedInput) => { v.candidates[0].end = NaN; },
    ]) {
      const value = structuredClone(repeated); mutate(value);
      expect(() => bindPositionedSelection(value)).toThrow();
    }
  });
  it('clones caller data and never builds a selection schema for abstention', () => {
    const input = structuredClone(repeated); const r = bindPositionedSelection(input);
    input.candidates[0].candidateId = 'changed';
    expect(positionedSelectionSchema(r).properties.candidateId.enum).toEqual(['first', 'second']);
    const empty = bindPositionedSelection({ ...repeated, candidates: [] });
    expect(() => positionedSelectionSchema(empty)).toThrow('Abstention');
    expect(() => parsePositionedSelection(empty, reply(empty))).toThrow();
  });
});

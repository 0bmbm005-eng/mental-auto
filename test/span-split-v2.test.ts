import { sourceUnits } from "../src/advice-audit.js";
import { sliceChunkContent } from "../src/span-split-v2.js";
import { describe, it, expect } from 'vitest';
import {
  DEFAULT_SPLIT_V2_CONFIG,
  planSpanChunksV2,
  mergeChunkExtractionsV2,
  plan_span_chunks_v2,
  merge_chunk_extractions_v2,
  unitsToCandidateSpans,
  mapEvidenceToExtractedItems,
  type BoundaryKind,
  type CandidateSpan,
  type ExtractedItem,
  type SplitChunk,
} from '../src/span-split-v2.js';

function makeSpans(
  count: number,
  boundaries: Record<number, BoundaryKind> = {},
): CandidateSpan[] {
  return Array.from({ length: count }, (_, i) => ({
    span_id: `span_${String(i + 1).padStart(2, '0')}`,
    start: i * 10,
    end: i * 10 + 9,
    order: i,
    speaker: i % 2 === 0 ? 'self' : 'other',
    boundary_kind: boundaries[i] ?? 'none',
    text: `候補テキスト${i + 1}。`,
  }));
}

function extractTargetItems(chunk: SplitChunk): ExtractedItem[] {
  return chunk.target_spans.map((span) => ({
    span_id: span.span_id,
    speaker: span.speaker ?? null,
    quote: span.text ?? null,
    confidence: 0.9,
    source_chunk: chunk.chunk_index,
  }));
}

describe('span-split-v2', () => {
  it('defaults split_v2_enabled to false and respects explicit opt-out', () => {
    expect(DEFAULT_SPLIT_V2_CONFIG.split_v2_enabled).toBe(false);
    const spans = makeSpans(35);
    const chunks = planSpanChunksV2(spans, { split_v2_enabled: false });
    expect(chunks).toHaveLength(1);
    expect(chunks[0].chunk_index).toBe(0);
    expect(chunks[0].context_spans).toEqual([]);
    expect(chunks[0].target_spans).toEqual(spans);
  });

  it.each([10, 20])('does not split when span count is %i (<= trigger_count)', (count) => {
    const spans = makeSpans(count);
    const chunks = planSpanChunksV2(spans);
    expect(chunks).toHaveLength(1);
    expect(chunks[0]).toEqual({
      chunk_index: 0,
      context_spans: [],
      target_spans: spans,
    });
  });

  it('splits 35 mixed-boundary spans into 10-15 target spans per chunk without overlap or loss', () => {
    // 0-indexed boundary positions:
    // Chunk 0 candidate sizes [12..15] -> indices 11..14:
    //   index 11 (size 12): sentence_end
    //   index 12 (size 13): paragraph (highest priority -> cut at size 13)
    //   index 13 (size 14): speaker_change
    // Chunk 1 starts at 13, candidate sizes [12..15] -> indices 24..27:
    //   index 24 (size 12): speaker_change (higher than sentence_end -> cut at size 12)
    //   index 25 (size 13): sentence_end
    // Chunk 2 starts at 25 -> remaining 10 spans (25..34)
    const spans = makeSpans(35, {
      11: 'sentence_end',
      12: 'paragraph',
      13: 'speaker_change',
      24: 'speaker_change',
      25: 'sentence_end',
    });

    const chunks = plan_span_chunks_v2(spans, { context_window: 2 });
    expect(chunks.map((c) => c.target_spans.length)).toEqual([13, 12, 10]);
    for (const chunk of chunks) {
      expect(chunk.target_spans.length).toBeGreaterThanOrEqual(10);
      expect(chunk.target_spans.length).toBeLessThanOrEqual(15);
    }

    // Context windows come from the tail of the immediately preceding chunk only
    expect(chunks[0].context_spans).toEqual([]);
    expect(chunks[1].context_spans.map((s) => s.span_id)).toEqual(['span_12', 'span_13']);
    expect(chunks[2].context_spans.map((s) => s.span_id)).toEqual(['span_24', 'span_25']);

    // Target spans are disjoint and cover all 35 spans in exact input order
    const flattenedTargetIds = chunks.flatMap((c) => c.target_spans.map((s) => s.span_id));
    expect(flattenedTargetIds).toEqual(spans.map((s) => s.span_id));
    expect(new Set(flattenedTargetIds).size).toBe(35);

    // Round-trip merge preserves all 35 items without drops or quarantine
    const merged = merge_chunk_extractions_v2(
      chunks.map((chunk) => [chunk, extractTargetItems(chunk)] as const),
    );
    expect(merged.items.map((item) => item.span_id)).toEqual(spans.map((s) => s.span_id));
    expect(merged.dropped_duplicates).toBe(0);
    expect(merged.quarantine_span_ids).toEqual([]);
  });

  it('splits 30 spans cleanly and respects natural boundary priority (paragraph > speaker_change > sentence_end)', () => {
    const spans = makeSpans(30, {
      11: 'sentence_end',
      13: 'speaker_change',
      14: 'paragraph',
    });
    const chunks = planSpanChunksV2(spans);
    expect(chunks.map((c) => c.target_spans.length)).toEqual([15, 15]);
    expect(chunks[1].context_spans.map((s) => s.span_id)).toEqual(['span_15']);
  });

  it('excludes extractions originating from read-only context_spans during merge', () => {
    const spans = makeSpans(25, { 11: 'paragraph' });
    const chunks = planSpanChunksV2(spans, { context_window: 2 });
    expect(chunks).toHaveLength(2);
    expect(chunks[1].context_spans.map((s) => s.span_id)).toEqual(['span_11', 'span_12']);

    const chunk0Items = extractTargetItems(chunks[0]);
    const leakedContextItems: ExtractedItem[] = chunks[1].context_spans.map((span) => ({
      span_id: span.span_id,
      speaker: 'leaked',
      quote: 'leaked-from-context',
      confidence: 0.1,
      source_chunk: 1,
    }));
    const chunk1Items = [...leakedContextItems, ...extractTargetItems(chunks[1])];

    const merged = mergeChunkExtractionsV2([
      [chunks[0], chunk0Items],
      [chunks[1], chunk1Items],
    ]);

    expect(merged.items).toHaveLength(25);
    expect(merged.dropped_duplicates).toBe(0);
    expect(merged.quarantine_span_ids).toEqual([]);
    const span12 = merged.items.find((item) => item.span_id === 'span_12');
    expect(span12?.source_chunk).toBe(0);
    expect(span12?.quote).not.toBe('leaked-from-context');
  });

  it('keeps first-seen primary chunk item and counts dropped_duplicates when duplicate span_ids appear', () => {
    const spans = makeSpans(4);
    const chunk0: SplitChunk = {
      chunk_index: 0,
      context_spans: [],
      target_spans: [spans[0], spans[1], spans[2]],
    };
    const chunk1: SplitChunk = {
      chunk_index: 1,
      context_spans: [spans[1]],
      // Intentionally include spans[2] in chunk1 target_spans to test boundary overlap dedup
      target_spans: [spans[2], spans[3]],
    };

    // Pass chunks out of order to verify chunk_index ascending sort
    const merged = mergeChunkExtractionsV2([
      [
        chunk1,
        [
          { span_id: 'span_03', speaker: 'late', quote: 'duplicate-from-chunk1', source_chunk: 1 },
          { span_id: 'span_04', speaker: 'other', quote: 'chunk1-target', source_chunk: 1 },
        ],
      ],
      [
        chunk0,
        [
          { span_id: 'span_01', speaker: 'self', quote: 'chunk0-first', source_chunk: 0 },
          { span_id: 'span_02', speaker: 'other', quote: 'chunk0-second', source_chunk: 0 },
          { span_id: 'span_03', speaker: 'primary', quote: 'primary-from-chunk0', source_chunk: 0 },
        ],
      ],
    ]);

    expect(merged.items.map((item) => item.span_id)).toEqual([
      'span_01',
      'span_02',
      'span_03',
      'span_04',
    ]);
    expect(merged.items[2].quote).toBe('primary-from-chunk0');
    expect(merged.items[2].source_chunk).toBe(0);
    expect(merged.dropped_duplicates).toBe(1);
    expect(merged.quarantine_span_ids).toEqual([]);
  });

  it('quarantines failed (null) chunk target_spans while preserving other chunks', () => {
    const spans = makeSpans(35, { 11: 'paragraph', 23: 'paragraph' });
    const chunks = planSpanChunksV2(spans);
    expect(chunks).toHaveLength(3);

    const merged = mergeChunkExtractionsV2([
      [chunks[0], extractTargetItems(chunks[0])],
      [chunks[1], null],
      [chunks[2], extractTargetItems(chunks[2])],
    ]);

    const expectedKeptIds = [
      ...chunks[0].target_spans.map((s) => s.span_id),
      ...chunks[2].target_spans.map((s) => s.span_id),
    ];
    const expectedQuarantineIds = chunks[1].target_spans.map((s) => s.span_id);

    expect(merged.items.map((item) => item.span_id)).toEqual(expectedKeptIds);
    expect(merged.dropped_duplicates).toBe(0);
    expect(merged.quarantine_span_ids).toEqual(expectedQuarantineIds);
  });

  it('quarantines missing span_ids only when total candidate spans exceed quarantine_threshold', () => {
    // 35 > 30: omission inside a non-null chunk must be explicitly quarantined
    const spans35 = makeSpans(35, { 11: 'paragraph', 23: 'paragraph' });
    const chunks35 = planSpanChunksV2(spans35);
    const merged35 = mergeChunkExtractionsV2([
      [chunks35[0], extractTargetItems(chunks35[0]).slice(0, -1)], // omit span_12
      [chunks35[1], extractTargetItems(chunks35[1])],
      [chunks35[2], extractTargetItems(chunks35[2])],
    ]);
    expect(merged35.items).toHaveLength(34);
    expect(merged35.quarantine_span_ids).toEqual(['span_12']);

    // 30 <= 30: omission inside a non-null chunk is not quarantined under threshold
    const spans30 = makeSpans(30, { 14: 'paragraph' });
    const chunks30 = planSpanChunksV2(spans30);
    const merged30 = mergeChunkExtractionsV2([
      [chunks30[0], extractTargetItems(chunks30[0]).slice(0, -1)], // omit span_15
      [chunks30[1], extractTargetItems(chunks30[1])],
    ]);
    expect(merged30.items).toHaveLength(29);
    expect(merged30.quarantine_span_ids).toEqual([]);
  });

  it('handles empty input, trigger boundary (20 vs 21), and forced max_chunk_size split', () => {
    expect(planSpanChunksV2([])).toEqual([]);
    expect(mergeChunkExtractionsV2([])).toEqual({
      items: [],
      dropped_duplicates: 0,
      quarantine_span_ids: [],
    });

    // Exactly trigger_count -> 1 chunk; trigger_count + 1 -> split
    expect(planSpanChunksV2(makeSpans(20), { trigger_count: 20 })).toHaveLength(1);
    const chunks21 = planSpanChunksV2(makeSpans(21), { trigger_count: 20 });
    expect(chunks21.map((c) => c.target_spans.length)).toEqual([15, 6]);

    // No natural boundaries at all -> forced cut at max_chunk_size (15 + 15 + 5 = 35)
    const forced = planSpanChunksV2(makeSpans(35));
    expect(forced.map((c) => c.target_spans.length)).toEqual([15, 15, 5]);
    expect(forced[1].context_spans.map((s) => s.span_id)).toEqual(['span_15']);
    expect(forced[2].context_spans.map((s) => s.span_id)).toEqual(['span_30']);
  });

  it('rejects invalid numeric parameters', () => {
    const spans = makeSpans(5);
    expect(() => planSpanChunksV2(spans, { trigger_count: 0 })).toThrow(RangeError);
    expect(() => planSpanChunksV2(spans, { target_chunk_size: 16, max_chunk_size: 15 })).toThrow(
      RangeError,
    );
    expect(() => planSpanChunksV2(spans, { context_window: -1 })).toThrow(RangeError);
    expect(() => mergeChunkExtractionsV2([], { quarantine_threshold: -1 })).toThrow(RangeError);
  });

  it('infers paragraph and sentence boundaries from source units and separates context leaks', () => {
    const content = '一文目。\n\n二文目。\n三文目';
    const units = [
      { id: 'u1', quote: '一文目。', start: 0, end: 4 },
      { id: 'u2', quote: '二文目。', start: 6, end: 10 },
      { id: 'u3', quote: '三文目', start: 11, end: 14 },
    ];
    const spans = unitsToCandidateSpans(content, units);
    expect(spans.map((s) => s.boundary_kind)).toEqual(['paragraph', 'sentence_end', 'none']);

    const chunk: SplitChunk = {
      chunk_index: 1,
      context_spans: [spans[0]],
      target_spans: [spans[1], spans[2]],
    };
    const mapped = mapEvidenceToExtractedItems(chunk, [
      { quote: '一文目。', kind: 'action' },
      { quote: '二文目。', kind: 'observation' },
    ]);
    expect(mapped.extracted.map((e) => e.span_id)).toEqual(['u1', 'u2']);
    expect(mapped.targetEvidence.map((e) => e.quote)).toEqual(['二文目。']);
  });
});

it('maps one quote per chunk to every covered target without duplicating evidence', () => {
  const spans = makeSpans(35, {11:'paragraph',23:'paragraph'});
  const chunks = planSpanChunksV2(spans);
  const merged = mergeChunkExtractionsV2(chunks.map(chunk => {
    const item = {quote:chunk.target_spans.map(span => span.text).join('')};
    const {extracted,targetEvidence} = mapEvidenceToExtractedItems(chunk,[item]);
    expect(targetEvidence).toEqual([item]);
    return [chunk,extracted];
  }));
  expect(merged.items.map(item => item.span_id)).toEqual(spans.map(span => span.span_id));
  expect(merged.quarantine_span_ids).toEqual([]);
});

it("maps partial multiline quotes by code point and excludes context", () => {
  const content = "🌱前文。背景。午後、机を\n片付けて作業した。" +
    Array.from({ length: 30 }, (_, i) => `観察${i}。`).join("");
  const units = sourceUnits(content);
  const spans = unitsToCandidateSpans(content, units);
  const chunk = { chunk_index: 1, context_spans: [spans[1]], target_spans: spans.slice(2, 4) };
  const { chunkContent, chunkFrom } = sliceChunkContent(content, units, chunk);
  expect(chunkFrom).toBe(4);
  const item = { quote: "机を\n片付けて" };
  const mapped = mapEvidenceToExtractedItems(chunk, [item, { quote: "背景。" }], chunkContent, chunkFrom);
  expect(mapped.targetEvidence).toEqual([item]);
  expect(mapped.extracted.map(e => e.span_id)).toEqual([spans[2].span_id, spans[3].span_id, spans[1].span_id]);
});

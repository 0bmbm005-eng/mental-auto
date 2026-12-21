export type BoundaryKind = 'paragraph' | 'speaker_change' | 'sentence_end' | 'none';

export interface CandidateSpan {
  span_id: string;
  start: number;
  end: number;
  order?: number;
  speaker?: string | null;
  boundary_kind?: BoundaryKind;
  text?: string;
}

export interface SplitChunk {
  chunk_index: number;
  context_spans: CandidateSpan[];
  target_spans: CandidateSpan[];
}

export interface ExtractedItem {
  span_id: string;
  speaker: string | null;
  quote: string | null;
  confidence?: number | null;
  source_chunk?: number;
}

export interface MergeResult {
  items: ExtractedItem[];
  dropped_duplicates: number;
  quarantine_span_ids: string[];
}

export interface SpanSplitV2Config {
  split_v2_enabled: boolean;
  trigger_count: number;
  target_chunk_size: number;
  max_chunk_size: number;
  context_window: number;
  quarantine_threshold: number;
}

export const DEFAULT_SPLIT_V2_CONFIG: Readonly<SpanSplitV2Config> = Object.freeze({
  split_v2_enabled: false,
  trigger_count: 20,
  target_chunk_size: 12,
  max_chunk_size: 15,
  context_window: 1,
  quarantine_threshold: 30,
});

export interface PlanSpanChunksV2Options {
  split_v2_enabled?: boolean;
  trigger_count?: number;
  target_chunk_size?: number;
  max_chunk_size?: number;
  context_window?: number;
}

export interface MergeChunkExtractionsV2Options {
  onDuplicate?: (chunkIndex: number) => void;
  quarantine_threshold?: number;
}

const BOUNDARY_PRIORITY: Record<BoundaryKind, number> = {
  paragraph: 3,
  speaker_change: 2,
  sentence_end: 1,
  none: 0,
};

function boundaryPriority(kind: BoundaryKind | undefined): number {
  if (!kind) return 0;
  return BOUNDARY_PRIORITY[kind] ?? 0;
}

function assertPositiveInt(name: string, value: number): void {
  if (!Number.isSafeInteger(value) || value < 1) {
    throw new RangeError(`${name} must be a positive safe integer`);
  }
}

function assertNonNegativeInt(name: string, value: number): void {
  if (!Number.isSafeInteger(value) || value < 0) {
    throw new RangeError(`${name} must be a non-negative safe integer`);
  }
}

/**
 * Pure v2 splitter for high-density candidate spans.
 * Keeps input order, prefers natural boundaries in [target_chunk_size, max_chunk_size],
 * attaches up to context_window previous spans as read-only context, and never overlaps target_spans.
 */
export function planSpanChunksV2(
  spans: ReadonlyArray<CandidateSpan>,
  options: PlanSpanChunksV2Options = {},
): SplitChunk[] {
  const splitV2Enabled = options.split_v2_enabled ?? true;
  const triggerCount = options.trigger_count ?? DEFAULT_SPLIT_V2_CONFIG.trigger_count;
  const targetChunkSize = options.target_chunk_size ?? DEFAULT_SPLIT_V2_CONFIG.target_chunk_size;
  const maxChunkSize = options.max_chunk_size ?? DEFAULT_SPLIT_V2_CONFIG.max_chunk_size;
  const contextWindow = options.context_window ?? DEFAULT_SPLIT_V2_CONFIG.context_window;

  assertPositiveInt('trigger_count', triggerCount);
  assertPositiveInt('target_chunk_size', targetChunkSize);
  assertPositiveInt('max_chunk_size', maxChunkSize);
  assertNonNegativeInt('context_window', contextWindow);
  if (maxChunkSize < targetChunkSize) {
    throw new RangeError('max_chunk_size must be greater than or equal to target_chunk_size');
  }

  if (spans.length === 0) {
    return [];
  }

  if (!splitV2Enabled || spans.length <= triggerCount) {
    return [
      {
        chunk_index: 0,
        context_spans: [],
        target_spans: [...spans],
      },
    ];
  }

  const chunks: SplitChunk[] = [];
  let cursor = 0;

  while (cursor < spans.length) {
    const remaining = spans.length - cursor;
    let size: number;

    if (remaining <= maxChunkSize) {
      size = remaining;
    } else {
      let bestSize = maxChunkSize;
      let bestPriority = 0;
      const upper = Math.min(maxChunkSize, remaining);
      for (let candidateSize = targetChunkSize; candidateSize <= upper; candidateSize++) {
        const priority = boundaryPriority(spans[cursor + candidateSize - 1].boundary_kind);
        if (priority > bestPriority) {
          bestPriority = priority;
          bestSize = candidateSize;
        }
      }
      size = bestSize;
    }

    const targetSpans = spans.slice(cursor, cursor + size);
    const prevTargetSpans = chunks.length > 0 ? chunks[chunks.length - 1].target_spans : [];
    const contextSpans =
      chunks.length > 0 && contextWindow > 0 ? prevTargetSpans.slice(-contextWindow) : [];

    chunks.push({
      chunk_index: chunks.length,
      context_spans: contextSpans,
      target_spans: targetSpans,
    });

    cursor += size;
  }

  return chunks;
}

/**
 * Pure v2 merger for chunked span extractions.
 * Processes chunks in ascending chunk_index order, excludes non-target (context) extractions,
 * deduplicates by first-seen span_id, and quarantines failed chunks or missing spans above threshold.
 */
export function mergeChunkExtractionsV2(
  chunkResults: ReadonlyArray<readonly [SplitChunk, ReadonlyArray<ExtractedItem> | null]>,
  options: MergeChunkExtractionsV2Options = {},
): MergeResult {
  const quarantineThreshold =
    options.quarantine_threshold ?? DEFAULT_SPLIT_V2_CONFIG.quarantine_threshold;
  assertNonNegativeInt('quarantine_threshold', quarantineThreshold);

  if (chunkResults.length === 0) {
    return {
      items: [],
      dropped_duplicates: 0,
      quarantine_span_ids: [],
    };
  }

  const ordered = [...chunkResults].sort((a, b) => a[0].chunk_index - b[0].chunk_index);

  const items: ExtractedItem[] = [];
  const seenSpanIds = new Set<string>();
  const quarantineSet = new Set<string>();
  const allTargetSpanIds: string[] = [];
  const allTargetSpanSet = new Set<string>();
  let droppedDuplicates = 0;

  for (const [chunk, extracted] of ordered) {
    const chunkTargetIds = new Set<string>();
    for (const span of chunk.target_spans) {
      chunkTargetIds.add(span.span_id);
      if (!allTargetSpanSet.has(span.span_id)) {
        allTargetSpanSet.add(span.span_id);
        allTargetSpanIds.push(span.span_id);
      }
    }

    if (extracted === null) {
      for (const span of chunk.target_spans) {
        quarantineSet.add(span.span_id);
      }
      continue;
    }

    for (const item of extracted) {
      if (!chunkTargetIds.has(item.span_id)) {
        continue;
      }
      if (seenSpanIds.has(item.span_id)) {
        droppedDuplicates += 1;
        options.onDuplicate?.(chunk.chunk_index);
        continue;
      }
      seenSpanIds.add(item.span_id);
      items.push({ ...item });
    }
  }

  if (allTargetSpanIds.length > quarantineThreshold) {
    for (const spanId of allTargetSpanIds) {
      if (!seenSpanIds.has(spanId)) {
        quarantineSet.add(spanId);
      }
    }
  }

  return {
    items,
    dropped_duplicates: droppedDuplicates,
    quarantine_span_ids: [...quarantineSet],
  };
}

export interface SourceUnitLike {
  id: string;
  quote: string;
  start: number;
  end: number;
}

export interface EvidenceLike {
  quote: string;
  kind: string;
}

/**
 * Convert source coverage units (code-point offsets) into CandidateSpan[] with inferred boundaries.
 */
export function unitsToCandidateSpans(
  content: string,
  units: ReadonlyArray<SourceUnitLike>,
): CandidateSpan[] {
  const chars = Array.from(content);
  return units.map((unit, index) => {
    const nextStart = index + 1 < units.length ? units[index + 1].start : chars.length;
    const between = chars.slice(unit.end, nextStart).join('');
    let boundaryKind: BoundaryKind = 'none';
    if (/\n\s*\n/u.test(between) || (unit.quote.endsWith('\n') && /^\s*\n/u.test(between))) {
      boundaryKind = 'paragraph';
    } else if (/[。！？!?]\s*$/u.test(unit.quote)) {
      boundaryKind = 'sentence_end';
    }
    return {
      span_id: unit.id,
      start: unit.start,
      end: unit.end,
      order: index,
      speaker: null,
      boundary_kind: boundaryKind,
      text: unit.quote,
    };
  });
}

function spanMatchesQuote(span: CandidateSpan, quote: string): boolean {
  const text = span.text ?? '';
  if (!text || !quote) return false;
  return text.includes(quote) || quote.includes(text.trim());
}

/**
 * Map extracted daily evidence items to chunk span_ids, separating target items from context-only leaks.
 */
export function mapEvidenceToExtractedItems<T extends EvidenceLike>(
  chunk: SplitChunk,
  evidence: ReadonlyArray<T>,
  chunkContent?: string,
  chunkFrom?: number,
): { extracted: ExtractedItem[]; targetEvidence: T[] } {
  const extracted: ExtractedItem[] = [];
  const targetEvidence: T[] = [];

  for (const item of evidence) {
    let overlaps = (span: CandidateSpan) => spanMatchesQuote(span, item.quote);
    if (chunkContent !== undefined && chunkFrom !== undefined) {
      const starts: number[] = [];
      const length = Array.from(item.quote).length;
      for (let at = chunkContent.indexOf(item.quote); length && at >= 0; at = chunkContent.indexOf(item.quote, at + 1)) {
        starts.push(chunkFrom + Array.from(chunkContent.slice(0, at)).length);
      }
      overlaps = span => starts.some(start => start < span.end && start + length > span.start);
    }
    const targets = chunk.target_spans.filter(overlaps);
    if (targets.length) targetEvidence.push(item);
    const matches = targets.length ? targets : chunk.context_spans.filter(overlaps);
    for (const span of matches) {
      extracted.push({
        span_id: span.span_id,
        speaker: span.speaker ?? null,
        quote: item.quote,
        confidence: null,
        source_chunk: chunk.chunk_index,
      });
    }
  }

  return { extracted, targetEvidence };
}

export {
  planSpanChunksV2 as plan_span_chunks_v2,
  mergeChunkExtractionsV2 as merge_chunk_extractions_v2,
};

export function sliceChunkContent(content: string, units: ReadonlyArray<SourceUnitLike>, chunk: SplitChunk) {
  const chars = Array.from(content);
  const firstTargetOrder = chunk.target_spans[0].order ?? 0;
  const lastTargetOrder = chunk.target_spans[chunk.target_spans.length-1].order ?? firstTargetOrder;
  const targetFrom = chunk.chunk_index === 0 ? 0 : chunk.target_spans[0].start;
  const targetTo = units[lastTargetOrder+1]?.start ?? chars.length;
  const chunkFrom = chunk.context_spans.length > 0 ? chunk.context_spans[0].start : targetFrom;
  const chunkContent = chars.slice(chunkFrom,targetTo).join('');
  const targetContent = chars.slice(targetFrom,targetTo).join('');
  return { chunkContent, targetContent, chunkFrom };
}

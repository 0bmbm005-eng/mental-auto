import { createHash } from 'node:crypto';
import { validateAnnotationReview } from './annotation-review.js';
import { bindPositionedSelection, parsePositionedSelection, type PositionedInput } from './positional-selection.js';

type Span = { quote: string; start: number; end: number };
type Answer = { caseId: string; decision: string; spans: Span[] };
type Row = { caseId: string; status: string; bound?: PositionedInput & { requestId: string }; request?: { messages: { role: string; content: string }[] }; response?: string; selection?: Record<string, unknown>; contextOffset?: unknown };
const digest = (text: string) => createHash('sha256').update(text).digest('hex');
const sameSpan = (a: Span, b: Span) => a.start === b.start && a.end === b.end && a.quote === b.quote;

/** Offline agreement with one declared review, never a proof of semantic correctness. */
export function scoreAnnotationSelections(packetText: string, review: unknown, outputs: unknown) {
  const validation = validateAnnotationReview(packetText, review);
  const packet = JSON.parse(packetText) as { cases: Omit<PositionedInput, 'candidates'>[] };
  const answers = (review as { items: Answer[] }).items;
  if (!Array.isArray(outputs)) throw new Error('Expected candidate pipeline output array');
  const rows = new Map<string, { status: string; candidates: Span[]; selected?: Span }>();
  for (const raw of outputs) {
    const row = raw as Row;
    const input = packet.cases.find(c => c.caseId === row?.caseId);
    if (!input || rows.has(row.caseId) || !['selected', 'abstain', 'error'].includes(row.status))
      throw new Error('Unknown, duplicate, or unevaluated pipeline result');
    if (row.contextOffset !== undefined) throw new Error('Focused output requires its own position restoration audit');
    const userMessages = row.request?.messages.filter(m => m.role === 'user');
    const bound = userMessages ? (userMessages.length === 1 ? JSON.parse(userMessages[0].content) : null) : row.bound;
    if (!bound || !Array.isArray(bound.candidates)) throw new Error('Missing bound pipeline input');
    const expected = bindPositionedSelection({ ...input, candidates: bound.candidates });
    const { requestId: boundId, ...boundPayload } = bound;
    if (bindPositionedSelection(boundPayload).requestId !== boundId) throw new Error('Changed bound pipeline payload');
    if (bound.requestId !== expected.requestId || bound.caseId !== input.caseId || bound.source !== input.source ||
        Object.entries(expected.target).some(([key, value]) => bound.target?.[key] !== value)) throw new Error('Pipeline input differs from annotation packet');
    if (row.bound) {
      const { requestId, ...payload } = row.bound;
      if (requestId !== expected.requestId || bindPositionedSelection(payload).requestId !== expected.requestId)
        throw new Error('Conflicting bound pipeline input');
    }
    let selected: Span | undefined;
    if (row.status === 'selected') {
      if (typeof row.response !== 'string' || !row.selection) throw new Error('Missing original selection response');
      const parsed = parsePositionedSelection(expected, row.response);
      if (Object.entries(parsed).some(([key, value]) => row.selection![key] !== value))
        throw new Error('Selection differs from original response');
      selected = { quote: parsed.selectedQuote, start: parsed.start, end: parsed.end };
    }
    rows.set(row.caseId, { status: row.status, candidates: expected.candidates, selected });
  }
  const cases = packet.cases.map(input => {
    const answer = answers.find(a => a.caseId === input.caseId);
    const row = rows.get(input.caseId);
    const determinate = answer?.decision === 'annotated';
    const candidateContainsHumanSpan = answer?.spans.some(span => row?.candidates.some(c => sameSpan(span, c))) ?? false;
    const matchesHumanSpan = !!row?.selected && !!answer?.spans.some(span => sameSpan(span, row.selected!));
    const outcome = !answer || answer.decision === 'unresolved' ? 'unscored' : !row ? 'missing' :
      row.status === 'error' ? 'error' : row.status === 'abstain' ? 'abstain' :
      answer.decision === 'ambiguous' ? (matchesHumanSpan ? 'ambiguous-alternative-match' : 'ambiguous-alternative-mismatch') :
      matchesHumanSpan ? 'match' : 'mismatch';
    return { caseId: input.caseId, decision: answer?.decision ?? 'missing', determinate, outcome,
      candidateContainsHumanSpan, humanSpans: answer?.spans ?? [], selected: row?.selected ?? null };
  });
  const determinate = cases.filter(c => c.determinate);
  const matched = determinate.filter(c => c.outcome === 'match').length;
  const selected = determinate.filter(c => ['match', 'mismatch'].includes(c.outcome)).length;
  return { schemaVersion: 1, sourceSha256: digest(packetText), reviewSha256: digest(JSON.stringify(review)),
    outputSha256: digest(JSON.stringify(outputs)), annotator: (review as { annotator: unknown }).annotator, reviewValidation: validation, cases,
    summary: { cases: cases.length, determinate: determinate.length, matched, selected,
      candidateCovered: determinate.filter(c => c.candidateContainsHumanSpan).length,
      mismatched: determinate.filter(c => c.outcome === 'mismatch').length,
      abstained: cases.filter(c => c.outcome === 'abstain').length,
      errors: cases.filter(c => c.outcome === 'error').length, missing: cases.filter(c => c.outcome === 'missing').length,
      unscored: cases.filter(c => !c.determinate).length,
      matchRate: determinate.length ? matched / determinate.length : null,
      matchRateAmongSelected: selected ? matched / selected : null },
    needsReview: validation.needsReview || cases.some(c => c.outcome !== 'match'),
    note: 'Agreement with one review is not semantic accuracy. Ambiguous, unresolved, and no-relative-clause labels are excluded from the determinate span denominator. Abstention is never counted as a correct negative. Independence remains unverified.' };
}

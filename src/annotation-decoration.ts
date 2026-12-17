import { createHash } from 'node:crypto';
import { compareAnnotationReviews } from './annotation-review.js';
import type { scoreAnnotationSelections } from './annotation-score.js';

type Span = { start: number; end: number; quote: string };
type Packet = { cases: { caseId: string; source: string; target: { start: number } }[] };
type Score = ReturnType<typeof scoreAnnotationSelections>;
type Policy = { schemaVersion: 1; sourceSha256: string; policyId: string;
  decorations: { caseId: string; span: Span; reason: string }[] };
const hash = (text: string) => createHash('sha256').update(text).digest('hex');
const exact = (v: unknown, keys: string[]) => !!v && typeof v === 'object' && !Array.isArray(v) &&
  Object.keys(v).sort().join(',') === [...keys].sort().join(',');

/** Explicit, source-bound emoji decisions; never infer that every emoji is decoration. */
export function validateDecorationPolicy(packetText: string, value: unknown): Policy {
  const packet = JSON.parse(packetText) as Packet, policy = value as Policy;
  if (!exact(policy, ['schemaVersion', 'sourceSha256', 'policyId', 'decorations']) || policy.schemaVersion !== 1 ||
      policy.sourceSha256 !== hash(packetText) || typeof policy.policyId !== 'string' || !policy.policyId.trim() ||
      !Array.isArray(policy.decorations) || policy.decorations.length > 100)
    throw new Error('Invalid decoration policy or source hash');
  const seen = new Map<string, Span[]>();
  for (const item of policy.decorations) {
    const input = packet.cases.find(c => c.caseId === item?.caseId), span = item?.span;
    if (!exact(item, ['caseId', 'span', 'reason']) || !input || typeof item.reason !== 'string' || !item.reason.trim() ||
        !exact(span, ['start', 'end', 'quote']) || !Number.isInteger(span.start) || !Number.isInteger(span.end) ||
        span.start < 0 || span.start >= span.end || span.end > input.target.start || typeof span.quote !== 'string' ||
        Array.from(input.source).slice(span.start, span.end).join('') !== span.quote ||
        !/\p{Extended_Pictographic}/u.test(span.quote) || !/^(?:\p{Extended_Pictographic}|\p{Emoji_Modifier}|\uFE0F|\u200D)+$/u.test(span.quote))
      throw new Error('Invalid decoration span or reason');
    const previous = seen.get(input.caseId) ?? [];
    if (previous.some(s => span.start < s.end && s.start < span.end)) throw new Error('Overlapping decoration spans');
    seen.set(input.caseId, [...previous, span]);
  }
  return structuredClone(policy);
}

function normalize(source: string, caseId: string, span: Span, policy: Policy) {
  const removed = policy.decorations.filter(d => d.caseId === caseId && d.span.start >= span.start && d.span.end <= span.end);
  const chars = Array.from(source), segments: Span[] = [];
  for (let i = span.start; i < span.end; i++) {
    if (removed.some(d => i >= d.span.start && i < d.span.end)) continue;
    const previous = segments.at(-1);
    if (previous?.end === i) { previous.end++; previous.quote += chars[i]; }
    else segments.push({ start: i, end: i + 1, quote: chars[i] });
  }
  return { segments, removed: removed.map(d => ({ ...d.span, reason: d.reason })) };
}
const signature = (v: ReturnType<typeof normalize>) => v.segments.map(s => s.quote).join('').trim()
  ? JSON.stringify(v.segments) : null;

/** Add a separate metric to already validated raw scores; raw results stay untouched. */
export function compareDecoratedSelections(packetText: string, score: Score, value: unknown) {
  const policy = validateDecorationPolicy(packetText, value);
  if (score.sourceSha256 !== policy.sourceSha256) throw new Error('Score and decoration source differ');
  const packet = JSON.parse(packetText) as Packet;
  const cases = score.cases.map(row => {
    const input = packet.cases.find(c => c.caseId === row.caseId)!;
    const humanSpans = row.humanSpans.map(s => normalize(input.source, row.caseId, s, policy));
    const selected = row.selected ? normalize(input.source, row.caseId, row.selected, policy) : null;
    const selectedSignature = selected ? signature(selected) : null;
    const matches = selectedSignature !== null && humanSpans.some(s => signature(s) === selectedSignature);
    const outcome = ['match', 'mismatch', 'ambiguous-alternative-match', 'ambiguous-alternative-mismatch'].includes(row.outcome)
      ? row.decision === 'ambiguous' ? matches ? 'ambiguous-alternative-match' : 'ambiguous-alternative-mismatch'
        : matches ? 'match' : 'mismatch' : row.outcome;
    return { caseId: row.caseId, determinate: row.determinate, decision: row.decision, rawOutcome: row.outcome, outcome, humanSpans, selected };
  });
  const determinate = cases.filter(c => c.determinate), ambiguous = cases.filter(c => c.decision === 'ambiguous');
  return { schemaVersion: 1, sourceSha256: policy.sourceSha256, policySha256: hash(JSON.stringify(policy)), policy, cases,
    summary: { determinate: determinate.length, matched: determinate.filter(c => c.outcome === 'match').length,
      ambiguous: ambiguous.length, ambiguousMatched: ambiguous.filter(c => c.outcome === 'ambiguous-alternative-match').length,
      abstained: cases.filter(c => c.outcome === 'abstain').length, errors: cases.filter(c => c.outcome === 'error').length,
      missing: cases.filter(c => c.outcome === 'missing').length },
    note: 'Explicit decoration policy comparison, separate from raw agreement. Empty normalized spans never match. Policy decisions do not establish semantic accuracy.' };
}

/** Keep raw human agreement and report explicit decoration differences separately. */
export function compareDecoratedReviews(packetText: string, reviews: unknown[], value: unknown) {
  const raw = compareAnnotationReviews(packetText, reviews), policy = validateDecorationPolicy(packetText, value);
  const packet = JSON.parse(packetText) as Packet;
  const cases = raw.cases.map(row => {
    const input = packet.cases.find(c => c.caseId === row.caseId)!;
    const answers = row.answers.map(a => ({ annotatorId: a.annotatorId, decision: a.item?.decision ?? 'missing',
      spans: a.item?.spans.map(s => normalize(input.source, row.caseId, s, policy)) ?? [] }));
    const signatures = answers.map(a => {
      if (['missing', 'unresolved'].includes(a.decision)) return null;
      const spans = a.spans.map(signature);
      if (spans.some(s => s === null)) return null;
      return JSON.stringify([a.decision, [...new Set(spans)].sort()]);
    });
    return { caseId: row.caseId, rawAgreement: row.agreement, answers,
      agreement: signatures.every(s => s !== null && s === signatures[0]) };
  });
  return { raw, decorationComparison: { policy, policySha256: hash(JSON.stringify(policy)), cases,
    agreed: cases.filter(c => c.agreement).length, comparable: raw.comparable, independenceVerified: false } };
}

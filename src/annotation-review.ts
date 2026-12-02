import { createHash } from 'node:crypto';
import { bindPositionedSelection, type PositionedInput } from './positional-selection.js';

/** Validate declarations and positions. This cannot verify who annotated the data. */
export function validateAnnotationReview(packetText: string, review: unknown) {
  const packet = JSON.parse(packetText) as { cases: Omit<PositionedInput, 'candidates'>[] };
  if (!Array.isArray(packet.cases) || !packet.cases.length) throw new Error('Missing annotation inputs');
  const inputs = new Map<string, Omit<PositionedInput, 'candidates'>>();
  for (const input of packet.cases) {
    bindPositionedSelection({ ...input, candidates: [] });
    if (inputs.has(input.caseId)) throw new Error('Duplicate annotation input');
    inputs.set(input.caseId, input);
  }
  const value = review as { schemaVersion?: unknown; sourceSha256?: unknown; annotator?: { id?: unknown; kind?: unknown; method?: unknown; independenceDeclared?: unknown }; items?: unknown };
  const author = value?.annotator;
  if (value?.schemaVersion !== 1 || value.sourceSha256 !== createHash('sha256').update(packetText).digest('hex') ||
      !author || typeof author.id !== 'string' || !author.id.trim() ||
      typeof author.kind !== 'string' || !['human', 'model', 'author'].includes(author.kind) ||
      typeof author.method !== 'string' || !['blind-review', 'assisted-review', 'self-review'].includes(author.method) ||
      typeof author.independenceDeclared !== 'boolean' || !Array.isArray(value.items))
    throw new Error('Invalid annotation metadata or source hash');
  if (author.independenceDeclared && (author.kind !== 'human' || author.method !== 'blind-review'))
    throw new Error('Independent review requires a human blind-review declaration');
  const seen = new Set<string>();
  let annotated = 0, ambiguous = 0, notRelative = 0, unresolved = 0;
  for (const item of value.items) {
    if (!item || typeof item !== 'object' || !inputs.has(item.caseId) || seen.has(item.caseId) ||
        !['annotated', 'ambiguous', 'not-relative-clause', 'unresolved'].includes(item.decision) ||
        typeof item.note !== 'string' || !Array.isArray(item.spans)) throw new Error('Invalid annotation item');
    seen.add(item.caseId);
    const input = inputs.get(item.caseId)!;
    const spans = new Set<string>();
    for (const span of item.spans) {
      if (!span || Object.keys(span).sort().join(',') !== 'end,quote,start' || typeof span.quote !== 'string' || !span.quote.trim() ||
          !Number.isInteger(span.start) || !Number.isInteger(span.end) || span.start < 0 || span.start >= span.end ||
          span.end > input.target.start || Array.from(input.source).slice(span.start, span.end).join('') !== span.quote ||
          spans.has(`${span.start}:${span.end}`)) throw new Error('Invalid annotation span');
      spans.add(`${span.start}:${span.end}`);
    }
    if (item.decision === 'annotated' && item.spans.length === 1) annotated++;
    else if (item.decision === 'ambiguous' && item.spans.length >= 2 && item.note.trim()) ambiguous++;
    else if (item.decision === 'not-relative-clause' && !item.spans.length && item.note.trim()) notRelative++;
    else if (item.decision === 'unresolved' && !item.spans.length && item.note.trim()) unresolved++;
    else throw new Error('Decision and spans disagree');
  }
  const missing = inputs.size - seen.size;
  return { cases: inputs.size, annotated, ambiguous, notRelative, unresolved, missing,
    needsReview: ambiguous + unresolved + missing > 0,
    independenceDeclared: author.independenceDeclared, independenceVerified: false,
    note: 'Valid metadata and verbatim positions do not establish independent annotation or semantic correctness.' };
}

/** Compare raw annotations without replacing disagreements with model guesses. */
export function compareAnnotationReviews(packetText: string, reviews: unknown[]) {
  if (!Array.isArray(reviews) || reviews.length < 2) throw new Error('Expected at least two annotation reviews');
  const validated = reviews.map(r => validateAnnotationReview(packetText, r));
  const rows = reviews as { annotator: { id: string; kind: string; method: string; independenceDeclared: boolean }; items: { caseId: string; decision: string; spans: { start: number; end: number; quote: string }[]; note: string }[] }[];
  if (new Set(rows.map(r => r.annotator.id)).size !== rows.length) throw new Error('Distinct annotator IDs required');
  const packet = JSON.parse(packetText) as { cases: { caseId: string }[] };
  const cases = packet.cases.map(c => {
    const answers = rows.map(r => ({ annotatorId: r.annotator.id, item: r.items.find(i => i.caseId === c.caseId) ?? null }));
    const signatures = answers.map(a => a.item && a.item.decision !== 'unresolved' ? JSON.stringify({ decision: a.item.decision, spans: a.item.spans.map(s => [s.start, s.end]).sort((a, b) => a[0] - b[0] || a[1] - b[1]) }) : null);
    return { caseId: c.caseId, agreement: signatures.every(s => s !== null && s === signatures[0]), answers };
  });
  const comparable = cases.filter(c => c.answers.every(a => a.item && a.item.decision !== 'unresolved'));
  return { reviewers: validated, cases, agreed: cases.filter(c => c.agreement).length, comparable: comparable.length,
    disagreementOrMissing: cases.filter(c => !c.agreement).length,
    allDeclaredBlindHumans: rows.every(r => r.annotator.kind === 'human' && r.annotator.method === 'blind-review' && r.annotator.independenceDeclared),
    independenceVerified: false, needsReview: cases.some(c => !c.agreement) || validated.some(v => v.needsReview),
    note: 'Agreement does not establish correctness or annotator independence. Preserve original reviews and adjudicate separately.' };
}

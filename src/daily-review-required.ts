import type { AdviceDailyEvidence, AdviceLogInput } from './index.js';

export class DailyReviewRequiredError extends Error {
  readonly safeEvidence: AdviceDailyEvidence[];
  readonly issue: { date: string; reason: string; proposals: AdviceDailyEvidence[]; error: string };
  constructor(log: AdviceLogInput, evidence: AdviceDailyEvidence[], index: number, reason: string, cause: unknown, endIndex = index + 2) {
    super(`Wish scope requires human review: ${reason}`, { cause });
    this.name = 'DailyReviewRequiredError';
    let start = Math.max(0, index);
    while (start > 0 && evidence[start - 1].kind === 'action' && !/[。！？!?]/u.test(evidence[start - 1].quote)) start--;
    const end = endIndex;
    const withheld = new Set(Array.from({ length: end - start }, (_, i) => start + i));
    const at = (quote: string) => { const result: number[] = []; for (let p = log.content.indexOf(quote); p >= 0; p = log.content.indexOf(quote, p + 1)) result.push(p); return result; };
    for (let i = 0; i < evidence.length; i++) {
      if (evidence[i].kind !== 'action' || /[。！？!?]/u.test(evidence[i].quote)) continue;
      for (let j = i + 1; j < evidence.length; j++) {
        if (evidence[j].kind !== 'wish') continue;
        const linked = at(evidence[i].quote).some(left => at(evidence[j].quote).some(right => right >= left + evidence[i].quote.length && !/[。！？!?]|(?:^|\n)#{1,2} /u.test(log.content.slice(left + evidence[i].quote.length, right))));
        if (linked) for (let k = i; k <= j; k++) withheld.add(k);
      }
    }
    this.safeEvidence = evidence.filter((_, i) => !withheld.has(i)).map(e => ({ ...e }));
    this.issue = { date: log.date, reason, proposals: evidence.filter((_, i) => withheld.has(i)).map(e => ({ ...e })), error: String(cause) };
  }
}

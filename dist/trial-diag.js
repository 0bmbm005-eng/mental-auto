import { randomUUID } from 'node:crypto';
import { DAILY_MODEL, DAILY_BATCH } from './reading-review.js';
import { readDailySources } from './mirrors.js';
import { DailyReviewRequiredError } from './daily-review-required.js';
import { normalizeEvidenceBoundaries, evidenceSourceCoverage } from './evidence-boundaries.js';
import { DEFAULT_SPLIT_V2_CONFIG, planSpanChunksV2, mergeChunkExtractionsV2, unitsToCandidateSpans, mapEvidenceToExtractedItems, } from './span-split-v2.js';
const api = 'http://127.0.0.1:11434/api/';
const forbidden = new Set(['text', 'raw', 'response', 'prompt', 'actor', 'date', 'filename', 'path']);
const reasons = ['NO_ACTION_WITH_SIGNAL', 'SPAN_GAP', 'LOW_CONFIDENCE_IS_SELF', 'FORMAT_FALLBACK', 'GATE_DISAGREEMENT', 'GEN_OVERFLOW', 'HIGH_RATIO_PER_SPAN'];
const buckets = ['NONE', 'HIGH_RATIO_PER_SPAN', 'DENSE_NO_MATCH', 'REPAIR_HEAVY'];
// Token-based partitioning is an estimate. Never cut inside a candidate unit.
export function planBatches(spans, tokens, maxSpans = 18, maxTokens = 2500) {
    check([spans, tokens, maxSpans, maxTokens].every(Number.isSafeInteger));
    check(spans >= 0 && tokens >= 0 && maxSpans > 0 && maxTokens > 0);
    const total = Math.max(1, Math.min(spans, Math.max(Math.ceil(spans / maxSpans), Math.ceil(tokens / maxTokens))));
    return Array.from({ length: total }, (_, i) => ({
        sub_batch_seq: i + 1, sub_batch_total: total,
        start: Math.floor(i * spans / total), end: Math.floor((i + 1) * spans / total),
    }));
}
export function circuit(threshold = 2) {
    check(Number.isSafeInteger(threshold) && threshold > 0);
    let streak = 0, trips = 0;
    return (high) => {
        streak = high ? streak + 1 : 0;
        if (streak === threshold)
            trips++;
        return { high_ratio_streak: streak, circuit_tripped_count: trips };
    };
}
export function trialRow(run_id, sample_seq, preloaded) {
    return {
        schema_version: 'trial_diag_v3', run_id, sample_seq, model: DAILY_MODEL, batch_size: DAILY_BATCH,
        sub_batch_seq: 1, sub_batch_total: 1, circuit_tripped_count: 0, high_ratio_streak: 0,
        split_replay: false, split_plan: [],
        preloaded, total_duration_ms: 0, load_duration_ms: 0,
        input: { prompt_tokens: 0, prompt_eval_ms: 0, prompt_chunks: 0, has_prefix_mismatch: false },
        generation: { eval_tokens: 0, eval_ms: 0, retry_triggered: false, retry_count: 0, stop_reason: 'error', tokens_per_span_ratio: 0,
            output_char_len: 0, chars_per_token: 0, think_or_preamble_tokens_est: 0 },
        cache: { prompt_eval_cached_count: null, cache_hit_ratio: null },
        extraction: { candidate_span_count: 0, parsed_record_count: 0, boundary_normalize_count: 0, repair_pass_count: 0,
            overflow_reason_bucket: 'NONE', action_count: 0, reading_gate_fired: false, reading_gate_count: 0, unclear_count: 0,
            unextracted_span_count: 0, span_bucket: "0", empty_span_count: 0, needs_review: false, review_reason_codes: [],
            is_self_counts: { self: 0, other: 0, mixed: 0, unclear: 0 } },
        status: 'ok', error_code: null,
    };
}
const ACTION_SIGNAL_RE = /読んだ|読み直した|した。|行った|買った|書いた/;
const SENTENCE_END_RE = /[。！？!?]\s*$/u;
export function classifySpanQuality(units, evidence, source) {
    const spans = evidence.map(({ quote }) => {
        const intervals = [];
        if (source !== undefined && quote) {
            const length = Array.from(quote).length;
            for (let at = source.indexOf(quote); at >= 0; at = source.indexOf(quote, at + 1)) {
                const start = Array.from(source.slice(0, at)).length;
                intervals.push({ start, end: start + length });
            }
        }
        return intervals;
    });
    const counts = {
        punctuated_unextracted_span_count: 0,
        unpunctuated_unextracted_span_count: 0,
        action_signal_omitted_count: 0,
        action_signal_non_action_count: 0,
    };
    for (const unit of units) {
        if (SENTENCE_END_RE.test(unit.quote))
            counts.punctuated_unextracted_span_count += unit.gaps.length;
        else
            counts.unpunctuated_unextracted_span_count += unit.gaps.length;
        if (!ACTION_SIGNAL_RE.test(unit.quote))
            continue;
        const { start, end } = unit;
        const covering = evidence.filter((e, i) => {
            if (source === undefined || start === undefined || end === undefined)
                return unit.quote.includes(e.quote) || e.quote.includes(unit.quote.trim());
            return spans[i].some(span => span.start < end && span.end > start);
        });
        if (!covering.length)
            counts.action_signal_omitted_count++;
        else if (!covering.some(e => e.kind === 'action'))
            counts.action_signal_non_action_count++;
    }
    return counts;
}
export function trialRowV4(run_id, sample_seq, preloaded) {
    const row = trialRow(run_id, sample_seq, preloaded);
    return { ...row, schema_version: 'trial_diag_v4',
        generation: { ...row.generation, tokens_per_candidate_span: 0 },
        extraction: { ...row.extraction, ...classifySpanQuality([], []), v2_dropped_duplicates: 0, v2_quarantined_span_count: 0 } };
}
function check(ok) {
    if (!ok)
        throw new Error('INVALID_DIAGNOSTIC');
}
// Closed schema. Check the serialized representation as well, including nested keys.
function validate(value, shape, key = '') {
    check(!forbidden.has(key.toLowerCase()));
    if (Array.isArray(shape)) {
        check(Array.isArray(value));
        if (key === 'split_plan') {
            for (const part of value)
                validate(part, { sub_batch_seq: 0, sub_batch_total: 0, start: 0, end: 0 });
        }
        else
            check(value.every(v => reasons.includes(v)));
    }
    else if (shape && typeof shape === 'object') {
        check(value && typeof value === 'object' && !Array.isArray(value));
        check(Object.keys(value).length === Object.keys(shape).length);
        for (const [k, v] of Object.entries(value)) {
            check(Object.hasOwn(shape, k));
            validate(v, shape[k], k);
        }
    }
    else if (key === 'run_id')
        check(typeof value === 'string' && /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/.test(value));
    else if (key === 'error_code')
        check(value === null || value === 'EXTRACTION_FAILED');
    else if (key === 'status')
        check(value === 'ok' || value === 'error' || value === 'review_required');
    else if (key === 'stop_reason')
        check(value === 'stop' || value === 'length' || value === 'error');
    else if (key === 'overflow_reason_bucket')
        check(buckets.some(b => b === value));
    else if (key === 'span_bucket')
        check(['0', '1_2', '3_5', '6_plus'].includes(String(value)) && typeof value === 'string');
    else if (key === 'batch_size')
        check(value === DAILY_BATCH);
    else if (typeof shape === 'boolean')
        check(typeof value === 'boolean');
    else if (typeof shape === 'number' || shape === null) {
        if (shape === null && value === null)
            return;
        check(typeof value === 'number' && Number.isFinite(value) && value >= 0);
        if (!key.endsWith('_ms') && key !== 'cache_hit_ratio' && key !== 'tokens_per_span_ratio' && key !== 'tokens_per_candidate_span' && key !== 'chars_per_token')
            check(Number.isSafeInteger(value));
    }
    else
        check(value === shape);
}
export function diagnosticLine(row, observe) {
    return serializeRow(row, trialRow('', 0, false), observe);
}
export function diagnosticLineV4(row, observe) {
    return serializeRow(row, trialRowV4('', 0, false), observe);
}
function serializeRow(row, shape, observe) {
    validate(row, shape);
    const { generation: g, extraction: x } = row;
    if ('tokens_per_candidate_span' in g) {
        g.tokens_per_candidate_span = Number((g.eval_tokens / Math.max(x.candidate_span_count, 1)).toFixed(4));
    }
    const gaps = x.unextracted_span_count;
    x.span_bucket = gaps === 0 ? '0' : gaps <= 2 ? '1_2' : gaps <= 5 ? '3_5' : '6_plus';
    g.chars_per_token = g.eval_tokens ? Number((g.output_char_len / g.eval_tokens).toFixed(4)) : 0;
    g.tokens_per_span_ratio = g.eval_tokens / Math.max(gaps, 1);
    const high = g.eval_tokens > 1024 || (gaps > 0 && g.tokens_per_span_ratio > 100);
    if (observe)
        Object.assign(row, observe(high));
    if (g.stop_reason === 'length' || high) {
        if (high && !x.review_reason_codes.includes('HIGH_RATIO_PER_SPAN'))
            x.review_reason_codes.push('HIGH_RATIO_PER_SPAN');
        if (!x.review_reason_codes.includes('GEN_OVERFLOW'))
            x.review_reason_codes.push('GEN_OVERFLOW');
        x.needs_review = true;
        if (row.status === 'ok')
            row.status = 'review_required';
    }
    x.overflow_reason_bucket = !x.review_reason_codes.includes('GEN_OVERFLOW') ? 'NONE'
        : x.repair_pass_count >= 2 ? 'REPAIR_HEAVY'
            : !x.parsed_record_count ? 'DENSE_NO_MATCH'
                : g.tokens_per_span_ratio > 100 ? 'HIGH_RATIO_PER_SPAN' : 'NONE';
    const n = row.input.prompt_tokens, cached = row.cache.prompt_eval_cached_count;
    row.input.prompt_chunks = Math.ceil(n / DAILY_BATCH);
    row.cache.cache_hit_ratio = !n ? 0 : cached === null ? null : cached / n;
    const line = JSON.stringify(row);
    validate(JSON.parse(line), shape);
    return line;
}
function recordCall(row, data, gate, primary) {
    const ms = (n) => typeof n === 'number' && n >= 0 ? n / 1e6 : 0;
    row.load_duration_ms += ms(data.load_duration);
    row.input.prompt_eval_ms += ms(data.prompt_eval_duration);
    row.generation.eval_ms += ms(data.eval_duration);
    if (typeof data.eval_count === 'number')
        row.generation.eval_tokens += data.eval_count;
    // Keep the same call scope as eval_tokens. Only numeric counters escape this block.
    const message = data.message;
    if (typeof message?.content === 'string') {
        const body = message.content;
        const length = Array.from(body).length;
        row.generation.output_char_len += length;
        const thinking = typeof message.thinking === 'string' ? Array.from(message.thinking).length : 0;
        const start = body.indexOf(primary ? '[' : '{');
        if (start >= 0 && typeof data.eval_count === 'number') {
            const prefix = thinking + Array.from(body.slice(0, start)).length;
            row.generation.think_or_preamble_tokens_est += Math.round(data.eval_count * prefix / (thinking + length));
        }
        if (primary) {
            try {
                const records = JSON.parse(body);
                if (Array.isArray(records))
                    row.extraction.parsed_record_count = records.filter(r => r && typeof r.quote === 'string' && r.quote.length && Object.keys(r).length === 2 &&
                        ['action', 'observation', 'wish', 'inference', 'selfEvaluation'].includes(r.kind)).length;
            }
            catch { /* The extractor owns error handling. */ }
        }
    }
    // Cache and chunks describe only the primary call, as in the regression suite.
    if (primary) {
        if (typeof data.prompt_eval_count === 'number')
            row.input.prompt_tokens = data.prompt_eval_count;
        if (typeof data.prompt_eval_cached_count === 'number')
            row.cache.prompt_eval_cached_count = data.prompt_eval_cached_count;
        // Ollama exposes token counts per call, not per source span.
        if (typeof data.eval_count === 'number' && data.eval_count <= 3)
            row.extraction.empty_span_count++;
        if (data.done_reason === 'stop')
            row.generation.stop_reason = 'stop';
    }
    if (data.done_reason === 'length')
        row.generation.stop_reason = 'length';
    if (!gate)
        return;
    const x = row.extraction;
    const result = JSON.parse(data.message.content);
    const valid = typeof result.actor === 'string' && result.actor.trim() && !result.actor.replace(/\s/g, '').includes('文面');
    const role = valid ? result.is_self : 'unclear';
    if (role === 'self' || role === 'implicit_self')
        x.is_self_counts.self++;
    else if (role === 'other')
        x.is_self_counts.other++;
    else {
        x.is_self_counts.unclear++;
        x.unclear_count++;
    }
}
function aggregate(rows) {
    const count = rows.length;
    const tokens = rows.reduce((n, r) => n + r.input.prompt_tokens, 0);
    const cached = rows.reduce((n, r) => n + (r.cache.prompt_eval_cached_count ?? 0), 0);
    const times = rows.map(r => r.total_duration_ms).sort((a, b) => a - b);
    return {
        circuit_tripped_count: rows[count - 1].circuit_tripped_count,
        parsed_records: rows.reduce((n, r) => n + r.extraction.parsed_record_count, 0),
        count, mean_ms: times.reduce((a, b) => a + b, 0) / count, p95_ms: times[Math.ceil(count * 0.95) - 1],
        cache_hit_ratio: rows.some(r => r.cache.prompt_eval_cached_count === null) ? null : tokens ? cached / tokens : 0,
        errors: rows.filter(r => r.status === 'error').length,
        overflows: rows.filter(r => r.extraction.review_reason_codes.includes('GEN_OVERFLOW')).length,
        length_stops: rows.filter(r => r.generation.stop_reason === 'length').length,
        reviews: rows.filter(r => r.extraction.needs_review).length,
        actions: rows.reduce((n, r) => n + r.extraction.action_count, 0),
        high_gap_count: rows.filter(r => r.extraction.unextracted_span_count >= 3).length,
    };
}
export function summaryLine(rows, replay = []) {
    return summarize(rows, replay, trialRow('', 0, false), aggregate);
}
export function summaryLineV4(rows, replay = []) {
    return summarize(rows, replay, trialRowV4('', 0, false), group => ({
        ...aggregate(group),
        punctuated_unextracted_span_count: group.reduce((n, r) => n + r.extraction.punctuated_unextracted_span_count, 0),
        unpunctuated_unextracted_span_count: group.reduce((n, r) => n + r.extraction.unpunctuated_unextracted_span_count, 0),
        action_signal_omitted_count: group.reduce((n, r) => n + r.extraction.action_signal_omitted_count, 0),
        action_signal_non_action_count: group.reduce((n, r) => n + r.extraction.action_signal_non_action_count, 0),
        v2_dropped_duplicates: group.reduce((n, r) => n + r.extraction.v2_dropped_duplicates, 0),
        v2_quarantined_span_count: group.reduce((n, r) => n + r.extraction.v2_quarantined_span_count, 0),
    }));
}
function summarize(rows, replay, shape, aggregate) {
    check(rows.length > 0);
    for (const part of replay)
        validate(part, shape);
    rows.forEach((r, i) => {
        check(r.run_id === rows[0].run_id && r.sample_seq === i + 1);
        validate(r, shape);
    });
    return JSON.stringify({ schema_version: shape.schema_version + '_summary', first: aggregate(rows.slice(0, 1)),
        warm: rows.length > 1 ? aggregate(rows.slice(1)) : null, all: aggregate(rows),
        replay: replay.length ? aggregate(replay) : null });
}
export async function runDiagnostics(args, factory) {
    const flags = [...args];
    function flag(name) {
        const i = flags.indexOf(name);
        if (i < 0)
            return false;
        flags.splice(i, 1);
        return true;
    }
    function limit(name, fallback) {
        const i = flags.indexOf(name);
        if (i < 0)
            return fallback;
        const value = Number(flags.splice(i, 2)[1]);
        check(Number.isSafeInteger(value) && value > 0 && value <= 2147483647);
        return value;
    }
    function nonNegativeLimit(name, fallback) {
        const i = flags.indexOf(name);
        if (i < 0)
            return fallback;
        const value = Number(flags.splice(i, 2)[1]);
        check(Number.isSafeInteger(value) && value >= 0 && value <= 2147483647);
        return value;
    }
    const split = flag('--diag-split');
    const splitV2 = flag('--diag-split-v2');
    const splitV2OnlyOnOverflow = flag('--split-v2-only-on-overflow');
    if (splitV2OnlyOnOverflow)
        check(splitV2);
    const diagV4 = flag('--diag-v4');
    const makeRow = diagV4 ? trialRowV4 : trialRow;
    check(!(split && splitV2));
    const maxSpans = limit('--max-spans-per-batch', 18);
    const maxTokens = limit('--max-prompt-tokens-per-batch', 2500);
    const splitV2Trigger = limit('--split-v2-trigger', DEFAULT_SPLIT_V2_CONFIG.trigger_count);
    const splitV2Target = limit('--split-v2-target', DEFAULT_SPLIT_V2_CONFIG.target_chunk_size);
    const splitV2Max = limit('--split-v2-max', DEFAULT_SPLIT_V2_CONFIG.max_chunk_size);
    const splitV2Context = nonNegativeLimit('--split-v2-context', DEFAULT_SPLIT_V2_CONFIG.context_window);
    if (splitV2)
        check(splitV2Max >= splitV2Target);
    const enforce = flag('--guard-enforce-timeout');
    const timeout = enforce ? limit('--guard-timeout-ms', 120000) : 0;
    const threshold = limit('--guard-streak', 2);
    const observe = circuit(threshold), observeReplay = circuit(threshold);
    let base = process.cwd();
    const i = flags.indexOf('--output-dir');
    if (i >= 0) {
        check(flags[i + 1] && !flags[i + 1].startsWith('-'));
        base = flags.splice(i, 2)[1];
    }
    // Only explicit opt-in may expand the default three-day window.
    const fifteen = flags.indexOf('--diag-15');
    if (fifteen >= 0)
        flags.splice(fifteen, 1);
    const provider = flags.indexOf('--advice-provider');
    check(provider >= 0 && flags[provider + 1] === 'ollama');
    flags.splice(provider, 2);
    check(flags.sort().join(' ') === '--advice --diag-stdout --grounded-advice' && flags.length === 3);
    const logs = fifteen < 0 ? await readDailySources(base, false, true)
        : (await readDailySources(base, false)).slice(-15);
    if (fifteen >= 0)
        check(logs.length === 15);
    function emit(sample, observer) {
        const line = diagV4 ? diagnosticLineV4(sample, observer) : diagnosticLine(sample, observer);
        process.stdout.write(line + '\n');
    }
    const rows = [], replay = [];
    let deadline;
    check(logs.length);
    const id = randomUUID();
    let row, calls = 0, changed = false, previousPrefix = '';
    const transport = async (url, init) => {
        check(url === api + 'chat');
        const req = JSON.parse(String(init?.body));
        check(req.model === DAILY_MODEL && req.options.num_batch === DAILY_BATCH);
        const primary = calls++ === 0, gate = !!req.format.properties?.actor;
        if (primary) {
            const prefix = req.messages[0].content;
            row.input.has_prefix_mismatch = !!previousPrefix && previousPrefix !== prefix;
            previousPrefix = prefix;
        }
        // Wish-scope checks and reading reviews are separate requests, not primary retries.
        if (!primary && req.format.type === 'array') {
            row.generation.retry_triggered = true;
            row.generation.retry_count++;
        }
        if (gate)
            row.extraction.reading_gate_count++;
        const signal = deadline && init?.signal ? AbortSignal.any([deadline, init.signal]) : deadline ?? init?.signal;
        const res = await fetch(url, { ...init, signal, redirect: 'error' });
        if (res.ok)
            recordCall(row, await res.clone().json(), gate, primary);
        return res;
    };
    const extract = factory(DAILY_MODEL, api + 'chat', transport, delta => { changed ||= delta; });
    async function measure(log, index) {
        const ps = await fetch(api + 'ps', { redirect: 'error', signal: AbortSignal.timeout(5000) });
        check(ps.ok);
        const loaded = (await ps.json()).models.some((m) => m.name === DAILY_MODEL);
        row = makeRow(id, index + 1, loaded);
        calls = 0;
        changed = false;
        const x = row.extraction, codes = x.review_reason_codes;
        const start = performance.now();
        let normalizedFallback = false;
        let items = [];
        deadline = timeout ? AbortSignal.timeout(timeout) : undefined;
        try {
            items = await extract(log);
        }
        catch (error) {
            if (error instanceof DailyReviewRequiredError) {
                normalizedFallback = true;
                items = normalizeEvidenceBoundaries(log.content, error.safeEvidence);
                if (['scope_transport_failed', 'scope_invalid_response'].includes(error.issue.reason))
                    row.error_code = 'EXTRACTION_FAILED';
            }
            else
                row.error_code = 'EXTRACTION_FAILED';
            codes.push('FORMAT_FALLBACK');
        }
        if (row.error_code && row.generation.stop_reason !== 'length')
            row.generation.stop_reason = 'error';
        row.total_duration_ms = Math.round(performance.now() - start);
        // The provider normalizes boundaries once before reading review, including
        // no-op passes. The safe-evidence fallback also runs one normalization.
        // The extractor rejects malformed JSON without repair. Neither fallback
        // nor parsing a response for diagnostics constitutes a repair attempt.
        x.boundary_normalize_count = Number(!row.error_code || x.reading_gate_count > 0 || normalizedFallback);
        const coverage = evidenceSourceCoverage(log, items);
        x.candidate_span_count = coverage.units.length;
        x.action_count = items.filter(e => e.kind === 'action').length;
        x.unextracted_span_count = coverage.units.reduce((n, u) => n + u.gaps.length, 0);
        if (diagV4)
            Object.assign(x, classifySpanQuality(coverage.units, items, log.content));
        x.reading_gate_fired = x.reading_gate_count > 0;
        if (x.unextracted_span_count)
            codes.push('SPAN_GAP');
        if (!x.action_count && ACTION_SIGNAL_RE.test(log.content))
            codes.push('NO_ACTION_WITH_SIGNAL');
        if (x.unclear_count)
            codes.push('LOW_CONFIDENCE_IS_SELF');
        if (changed)
            codes.push('GATE_DISAGREEMENT');
        x.needs_review = coverage.reviewRequired || codes.length > 0;
        row.status = row.error_code ? 'error' : x.needs_review ? 'review_required' : 'ok';
        return { sample: row, units: coverage.units, items };
    }
    for (const [index, log] of logs.entries()) {
        const { sample, units } = await measure(log, index);
        if (splitV2) {
            const candidateSpans = unitsToCandidateSpans(log.content, units);
            const chunks = planSpanChunksV2(candidateSpans, {
                split_v2_enabled: true,
                trigger_count: splitV2Trigger,
                target_chunk_size: splitV2Target,
                max_chunk_size: splitV2Max,
                context_window: splitV2Context,
            });
            sample.split_plan = chunks.length
                ? chunks.map(chunk => ({
                    sub_batch_seq: chunk.chunk_index + 1,
                    sub_batch_total: chunks.length,
                    start: chunk.target_spans[0].order ?? 0,
                    end: (chunk.target_spans[chunk.target_spans.length - 1].order ?? 0) + 1,
                }))
                : [{ sub_batch_seq: 1, sub_batch_total: 1, start: 0, end: 0 }];
            emit(sample, observe);
            rows.push(sample);
            if (chunks.length <= 1 || (sample.error_code && sample.generation.stop_reason !== 'length'))
                continue;
            const chars = Array.from(log.content);
            if (splitV2OnlyOnOverflow && !sample.extraction.review_reason_codes.includes('GEN_OVERFLOW'))
                continue;
            const pending = [];
            const chunkResults = [];
            for (const chunk of chunks) {
                const firstTargetOrder = chunk.target_spans[0].order ?? 0;
                const lastTargetOrder = chunk.target_spans[chunk.target_spans.length - 1].order ?? firstTargetOrder;
                const targetFrom = chunk.chunk_index === 0 ? 0 : chunk.target_spans[0].start;
                const targetTo = units[lastTargetOrder + 1]?.start ?? chars.length;
                const chunkFrom = chunk.context_spans.length > 0 ? chunk.context_spans[0].start : targetFrom;
                const chunkContent = chars.slice(chunkFrom, targetTo).join('');
                const targetContent = chars.slice(targetFrom, targetTo).join('');
                const { sample: sub, items: subItems } = await measure({ ...log, content: chunkContent }, index);
                if (sub.error_code) {
                    chunkResults.push([chunk, null]);
                }
                else {
                    const { extracted, targetEvidence } = mapEvidenceToExtractedItems(chunk, subItems);
                    chunkResults.push([chunk, extracted]);
                    if (chunk.context_spans.length > 0) {
                        const targetCoverage = evidenceSourceCoverage({ ...log, content: targetContent }, targetEvidence);
                        sub.extraction.candidate_span_count = targetCoverage.units.length;
                        sub.extraction.parsed_record_count = targetEvidence.length;
                        sub.extraction.action_count = targetEvidence.filter(e => e.kind === 'action').length;
                        sub.extraction.unextracted_span_count = targetCoverage.units.reduce((n, u) => n + u.gaps.length, 0);
                        if (diagV4)
                            Object.assign(sub.extraction, classifySpanQuality(targetCoverage.units, targetEvidence, targetContent));
                        const codes = sub.extraction.review_reason_codes.filter(c => c !== 'SPAN_GAP' && c !== 'NO_ACTION_WITH_SIGNAL');
                        if (sub.extraction.unextracted_span_count)
                            codes.push('SPAN_GAP');
                        if (!sub.extraction.action_count && ACTION_SIGNAL_RE.test(targetContent)) {
                            codes.push('NO_ACTION_WITH_SIGNAL');
                        }
                        sub.extraction.review_reason_codes = codes;
                        sub.extraction.needs_review = targetCoverage.reviewRequired || codes.length > 0;
                        sub.status = sub.extraction.needs_review ? 'review_required' : 'ok';
                    }
                }
                sub.split_replay = true;
                sub.sub_batch_seq = chunk.chunk_index + 1;
                sub.sub_batch_total = chunks.length;
                if (diagV4) {
                    pending.push({ chunk, sub: sub });
                    continue;
                }
                emit(sub, observeReplay);
                replay.push(sub);
            }
            if (diagV4) {
                const merged = mergeChunkExtractionsV2(chunkResults, {
                    onDuplicate(index) { pending[index].sub.extraction.v2_dropped_duplicates++; },
                });
                const quarantined = new Set(merged.quarantine_span_ids);
                for (const { chunk, sub } of pending) {
                    sub.extraction.v2_quarantined_span_count =
                        chunk.target_spans.filter(span => quarantined.has(span.span_id)).length;
                    emit(sub, observeReplay);
                    replay.push(sub);
                }
            }
            else
                mergeChunkExtractionsV2(chunkResults);
            continue;
        }
        const plan = planBatches(units.length, sample.input.prompt_tokens, maxSpans, maxTokens);
        sample.split_plan = plan;
        emit(sample, observe);
        rows.push(sample);
        if (!split || plan.length === 1 || sample.error_code)
            continue;
        // Preserve headings, separators and trailing whitespace. Unit offsets are code points.
        const chars = Array.from(log.content);
        for (const part of plan) {
            const from = part.start ? units[part.start].start : 0;
            const to = units[part.end]?.start ?? chars.length;
            const { sample: sub } = await measure({ ...log, content: chars.slice(from, to).join('') }, index);
            sub.split_replay = true;
            sub.sub_batch_seq = part.sub_batch_seq;
            sub.sub_batch_total = part.sub_batch_total;
            emit(sub, observeReplay);
            replay.push(sub);
        }
    }
    const summary = diagV4 ? summaryLineV4(rows, replay) : summaryLine(rows, replay);
    process.stdout.write(summary + '\n');
}

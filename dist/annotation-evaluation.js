import { mkdir, readFile, rename, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import { candidatePipeline, generateCandidates } from './candidate-pipeline.js';
import { bindPositionedSelection } from './positional-selection.js';
import { verifiedCloudForwarding } from './ollama-evaluation-log.js';
import { scoreAnnotationSelections } from './annotation-score.js';
/** Three independent trials through the existing pipeline; no human labels are read. */
export async function evaluateAnnotationPacket(packetText, outputDir, options = {}) {
    const inputs = JSON.parse(packetText)?.cases;
    if (!Array.isArray(inputs) || !inputs.length || inputs.length > 100)
        throw new Error('Expected 1–100 packet cases');
    const ids = new Set();
    for (const input of inputs) {
        bindPositionedSelection({ ...input, candidates: [] });
        if (ids.has(input.caseId))
            throw new Error('Duplicate packet case ID');
        ids.add(input.caseId);
    }
    if (options.run && !options.traffic)
        throw new Error('Live evaluation requires a traffic monitor');
    // Never reuse a directory: prior evidence is retained, not silently overwritten.
    await mkdir(outputDir);
    const save = async (name, value) => {
        const temporary = join(outputDir, `.${name}.tmp`);
        await writeFile(temporary, JSON.stringify(value, null, 2) + '\n', { flag: 'wx' });
        await rename(temporary, join(outputDir, name));
    };
    await writeFile(join(outputDir, 'packet.json'), packetText, { flag: 'wx' });
    const manifest = { schemaVersion: 1, sourceSha256: createHash('sha256').update(packetText).digest('hex'),
        started: new Date().toISOString(), ended: '', status: 'preparing', reason: '', trials: 3,
        cases: inputs.length, completed: 0, validForScoring: false, transport: options.post ? 'injected' : 'ollama' };
    const checkpoint = async () => {
        await save('traffic.json', options.traffic?.audit ?? []);
        await save('manifest.json', manifest);
    };
    const stop = async (status, reason) => {
        Object.assign(manifest, { status, reason, ended: new Date().toISOString() });
        await checkpoint();
        return manifest;
    };
    await checkpoint();
    try {
        if (options.run) {
            const reason = await options.traffic.preflight();
            if (reason)
                return await stop('blocked', reason);
        }
        const generated = await (options.generate ?? generateCandidates)(structuredClone(inputs));
        // Validate the whole batch and freeze requests before any model call.
        const preview = await candidatePipeline(inputs, true, { generate: async () => structuredClone(generated) });
        await save('preview.json', preview);
        if (!options.run)
            return await stop('preview', 'No model calls made');
        manifest.status = 'running';
        await checkpoint();
        for (let trial = 1; trial <= 3; trial++) {
            const outputs = [];
            for (let i = 0; i < inputs.length; i++) {
                const before = await options.traffic.check(0);
                if (before)
                    return await stop(manifest.completed ? 'invalid' : 'blocked', before);
                const [row] = await candidatePipeline([inputs[i]], false, {
                    generate: async () => [structuredClone(generated[i])], ...(options.post ? { post: options.post } : {}),
                });
                // Persist each actual result before checking traffic or starting another request.
                await save(`trial-${trial}-case-${String(i + 1).padStart(3, '0')}.json`, [row]);
                outputs.push(row);
                manifest.completed++;
                await save(`trial-${trial}.json`, outputs);
                const after = await options.traffic.check(row.status === 'abstain' ? 0 : 1);
                if (after)
                    return await stop('invalid', after);
                if (row.status === 'error')
                    return await stop('failed', 'Pipeline returned an error; saved output retained');
                const original = preview[i];
                if ('request' in row && JSON.stringify(row.request) !== JSON.stringify('request' in original ? original.request : null))
                    return await stop('invalid', 'Request differs from frozen preview');
                await checkpoint();
                options.progress?.(`trial ${trial}/3: ${i + 1}/${inputs.length} (${row.status})`);
            }
        }
        manifest.validForScoring = true;
        return await stop('completed', 'Three trials completed without unexpected local API traffic; verified cloud forwarding is recorded separately. Exclusivity is not independently proven');
    }
    catch (error) {
        manifest.validForScoring = false;
        return await stop('failed', String(error));
    }
}
/** Only completed, internally consistent runs may enter the three-trial report. */
export async function scoreAnnotationEvaluation(outputDir, review) {
    const read = async (name) => JSON.parse(await readFile(join(outputDir, name), 'utf8'));
    const manifest = await read('manifest.json');
    if (manifest.schemaVersion !== 1 || manifest.status !== 'completed' || manifest.validForScoring !== true ||
        !['ollama', 'injected'].includes(manifest.transport) ||
        manifest.trials !== 3 || !Number.isInteger(manifest.cases) || manifest.cases < 1 || manifest.cases > 100 ||
        manifest.completed !== manifest.cases * 3)
        throw new Error('Run is incomplete or invalid; no accuracy report produced');
    const packetText = await readFile(join(outputDir, 'packet.json'), 'utf8');
    const packet = JSON.parse(packetText);
    if (manifest.sourceSha256 !== createHash('sha256').update(packetText).digest('hex') || packet.cases.length !== manifest.cases)
        throw new Error('Run packet differs from manifest');
    const preview = await read('preview.json');
    if (!Array.isArray(preview) || preview.length !== manifest.cases)
        throw new Error('Missing frozen preview');
    const traffic = await read('traffic.json');
    if (!Array.isArray(traffic) || traffic[0]?.phase !== 'preflight' || !Array.isArray(traffic[0].recent) || traffic[0].recent.length)
        throw new Error('Missing or invalid traffic preflight');
    const forwardedProxies = new Set();
    for (const entry of traffic) {
        if (entry.forwarded !== undefined && (!Array.isArray(entry.forwarded) || !entry.forwarded.every(verifiedCloudForwarding)))
            throw new Error('Unverified cloud forwarding in traffic audit');
        for (const pair of entry.forwarded ?? []) {
            const p = pair.proxy;
            const identity = JSON.stringify([p.time, p.method, p.path, p.status, p.durationMs, p.route, p.model, p.result]);
            if (forwardedProxies.has(identity))
                throw new Error('Reused cloud forwarding in traffic audit');
            forwardedProxies.add(identity);
        }
    }
    let trafficIndex = 1;
    const checkTraffic = (expectedChats) => {
        const entry = traffic[trafficIndex++];
        if (entry?.phase !== 'checkpoint' || entry.error || entry.expectedChats !== expectedChats ||
            !Array.isArray(entry.events) || entry.events.length !== expectedChats ||
            entry.events.some((event) => event.method !== 'POST' || event.path !== '/api/chat' || event.status !== 200))
            throw new Error('Traffic audit differs from expected native requests');
    };
    const trials = [];
    for (let trial = 1; trial <= 3; trial++) {
        const rows = await read(`trial-${trial}.json`);
        if (!Array.isArray(rows) || rows.length !== manifest.cases)
            throw new Error('Missing trial results');
        for (let i = 0; i < rows.length; i++) {
            const row = rows[i], original = preview[i];
            checkTraffic(0);
            checkTraffic(row.status === 'abstain' ? 0 : 1);
            const journal = await read(`trial-${trial}-case-${String(i + 1).padStart(3, '0')}.json`);
            if (row.caseId !== packet.cases[i].caseId || !['selected', 'abstain'].includes(row.status) ||
                JSON.stringify(journal) !== JSON.stringify([row]))
                throw new Error('Trial differs from per-case journal');
            if (original.status === 'preview') {
                if (row.status !== 'selected' || JSON.stringify(row.request) !== JSON.stringify(original.request))
                    throw new Error('Trial request differs from frozen preview');
            }
            else if (original.status !== 'abstain' || row.status !== 'abstain' || JSON.stringify(row.bound) !== JSON.stringify(original.bound))
                throw new Error('Trial abstention differs from frozen preview');
        }
        trials.push(scoreAnnotationSelections(packetText, review, rows));
    }
    if (trafficIndex !== traffic.length)
        throw new Error('Unexpected additional traffic audit records');
    const cases = trials[0].cases.map((row, i) => ({ caseId: row.caseId, decision: row.decision,
        outcomes: trials.map(t => t.cases[i].outcome), allTrialsMatch: row.determinate && trials.every(t => t.cases[i].outcome === 'match') }));
    return { schemaVersion: 1, sourceSha256: manifest.sourceSha256, transport: manifest.transport, manifest, trials, cases,
        summary: { cases: cases.length, determinate: trials[0].summary.determinate,
            passedAllThree: cases.filter(c => c.allTrialsMatch).length,
            matchedTrials: trials.reduce((total, t) => total + t.summary.matched, 0),
            determinateTrials: trials[0].summary.determinate * 3,
            abstainedTrials: trials.reduce((total, t) => total + t.summary.abstained, 0) },
        needsReview: trials.some(t => t.needsReview),
        note: 'Agreement with the supplied review across three trials; no independent proof of semantic correctness or exclusive Ollama use. Do not treat simulated test output as live model evidence.' };
}

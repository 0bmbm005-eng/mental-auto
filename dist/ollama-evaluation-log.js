import { open } from 'node:fs/promises';
function durationMs(text) {
    let total = 0, length = 0;
    for (const match of text.matchAll(/(\d+(?:\.\d+)?)(ns|µs|us|ms|s|m|h)/g)) {
        total += Number(match[1]) * ({ ns: 0.000001, 'µs': 0.001, us: 0.001, ms: 1, s: 1000, m: 60000, h: 3600000 }[match[2]]);
        length += match[0].length;
    }
    if (!length || length !== text.length)
        throw new Error('Invalid API duration');
    return total;
}
export function parseProxyTraffic(text) {
    return text.split('\n').filter(Boolean).map(line => {
        const m = line.match(/^(\S+) route=(\S+) model=("(?:\\.|[^"\\])*") method=([A-Z]+) path=(\S+) status=(\d{3}) duration=(\S+) result=(\S+)$/);
        if (!m || !Number.isFinite(Date.parse(m[1])))
            throw new Error('Unrecognized Codex proxy log line');
        return { time: Date.parse(m[1]), route: m[2], model: JSON.parse(m[3]), method: m[4], path: m[5], status: Number(m[6]), durationMs: durationMs(m[7]), result: m[8] };
    });
}
export function verifiedCloudForwarding(value) {
    const pair = value;
    const s = pair?.server, p = pair?.proxy;
    return !!s && !!p && p.route === 'chatgpt' && /^gpt-/u.test(p.model) && ['ok', 'canceled'].includes(p.result) &&
        s.method === 'POST' && p.method === 'POST' && s.path === '/api/codex/v1/responses' && p.path === '/v1/responses' &&
        s.status === 200 && p.status === 200 && Number.isFinite(s.time) && Number.isFinite(p.time) &&
        Math.abs(s.time - p.time) <= 1000 && Number.isFinite(s.durationMs) && Number.isFinite(p.durationMs) && s.durationMs >= 0 && p.durationMs >= 0 &&
        // The server formatter truncates seconds to 10 ms, or long durations to 10 s.
        Math.abs(s.durationMs - p.durationMs) <= (s.durationMs >= 60000 ? 10000 : 10);
}
/** Ollama's local GIN timestamps in this project's JST environment. */
export function parseOllamaTraffic(text) {
    const events = [];
    for (const line of text.split('\n')) {
        if (!line.includes('[GIN]'))
            continue;
        const match = line.match(/\[GIN\]\s+(\d{4})\/(\d{2})\/(\d{2}) - (\d{2}:\d{2}:\d{2})\s*\|\s*(\d{3})\s*\|\s*([^|]+?)\s*\|[^|]*\|\s*([A-Z]+)\s+"([^"\s]+)"\s*$/);
        if (!match)
            throw new Error('Unrecognized Ollama API log line');
        const time = Date.parse(`${match[1]}-${match[2]}-${match[3]}T${match[4]}+09:00`);
        if (!Number.isFinite(time))
            throw new Error('Invalid Ollama API log timestamp');
        events.push({ time, status: Number(match[5]), durationMs: durationMs(match[6].trim()), method: match[7], path: match[8] });
    }
    return events;
}
/** No API calls. Missing/rotated/truncated logs and unexpected traffic fail closed.
 * Completed-request logs cannot prove exclusive use or detect all in-flight work.
 */
export function createEvaluationTraffic(logPath, now = () => Date.now(), proxyPath) {
    const cursors = new Map();
    const proxies = [];
    const consumed = new Set();
    const audit = [];
    async function read(path, initial) {
        const file = await open(path, 'r');
        try {
            const stat = await file.stat();
            const id = `${stat.dev}:${stat.ino}`;
            const previous = cursors.get(path);
            if (!stat.isFile() || (!initial && (!previous || previous.identity !== id || stat.size < previous.cursor)))
                throw new Error('Ollama log rotated or truncated');
            const start = initial ? Math.max(0, stat.size - 256 * 1024) : previous.cursor;
            const size = stat.size - start;
            if (size > 4 * 1024 * 1024)
                throw new Error('Ollama log grew beyond the audit limit');
            const buffer = Buffer.alloc(size);
            const { bytesRead } = await file.read(buffer, 0, size, start);
            if (bytesRead !== size)
                throw new Error('Incomplete Ollama log read');
            let text = buffer.toString('utf8');
            if (initial && start > 0)
                text = text.slice(text.indexOf('\n') + 1);
            if (text && !text.endsWith('\n'))
                throw new Error('Incomplete Ollama log line');
            cursors.set(path, { identity: id, cursor: stat.size });
            return text;
        }
        finally {
            await file.close();
        }
    }
    async function partition(events, initial) {
        if (proxyPath)
            proxies.push(...parseProxyTraffic(await read(proxyPath, initial)));
        const forwarded = [], active = [];
        for (const server of events) {
            const matches = proxies.filter(proxy => !consumed.has(proxy) && verifiedCloudForwarding({ server, proxy }));
            if (matches.length === 1) {
                consumed.add(matches[0]);
                forwarded.push({ server, proxy: matches[0] });
            }
            else
                active.push(server);
        }
        if (proxies.length > 10000)
            throw new Error('Proxy audit limit exceeded');
        return { forwarded, active };
    }
    return {
        audit,
        async preflight() {
            try {
                const events = parseOllamaTraffic(await read(logPath, true));
                const { active: recent, forwarded } = await partition(events.filter(e => e.time >= now() - 300_000), true);
                audit.push({ phase: 'preflight', recent, forwarded });
                if (!events.length)
                    return 'No API history available to audit';
                return recent.length ? 'Ollama API traffic observed within the last 5 minutes' : null;
            }
            catch (error) {
                audit.push({ phase: 'preflight', error: String(error) });
                return String(error);
            }
        },
        async check(expectedChats) {
            try {
                if (!cursors.has(logPath))
                    throw new Error('Traffic preflight has not completed');
                const raw = parseOllamaTraffic(await read(logPath, false));
                const { active: events, forwarded } = await partition(raw, false);
                audit.push({ phase: 'checkpoint', expectedChats, events, forwarded });
                if (events.length !== expectedChats || events.some(e => e.method !== 'POST' || e.path !== '/api/chat' || e.status !== 200))
                    return 'Unexpected or unconfirmed Ollama API traffic';
                return null;
            }
            catch (error) {
                audit.push({ phase: 'checkpoint', error: String(error) });
                return String(error);
            }
        },
    };
}

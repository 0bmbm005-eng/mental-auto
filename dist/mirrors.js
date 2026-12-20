import { createHash, randomUUID } from 'node:crypto';
import { mkdir, open, readFile, readdir, rename, stat, unlink } from 'node:fs/promises';
import { dirname, join } from 'node:path';
const hash = (s) => createHash('sha256').update(s).digest('hex');
export const isDailyDate = (s) => /^\d{4}-\d{2}-\d{2}$/.test(s) &&
    Number.isFinite(Date.parse(s + 'T00:00:00Z')) && new Date(s + 'T00:00:00Z').toISOString().slice(0, 10) === s;
export async function atomicText(path, text) {
    const temp = path + '.' + randomUUID() + '.tmp';
    try {
        let mode = 0o666;
        try {
            mode = (await stat(path)).mode & 0o777;
        }
        catch (e) {
            if (e.code !== 'ENOENT')
                throw e;
        }
        const file = await open(temp, 'wx', mode);
        try {
            await file.writeFile(text, 'utf8');
            await file.sync();
        }
        finally {
            await file.close();
        }
        await rename(temp, path);
        const directory = await open(dirname(path), 'r');
        try {
            await directory.sync();
        }
        finally {
            await directory.close();
        }
    }
    finally {
        await unlink(temp).catch(e => { if (e.code !== 'ENOENT')
            throw e; });
    }
}
export async function readDailySources(base, mirror = false, recentOnly = false) {
    const dir = join(base, mirror ? 'mirror-logs' : 'logs');
    const extension = mirror ? '.json' : '.md';
    const files = (await readdir(dir, { withFileTypes: true })).filter(e => e.isFile() &&
        e.name.endsWith(extension) && isDailyDate(e.name.slice(0, -extension.length))).sort((a, b) => a.name.localeCompare(b.name));
    const rows = [];
    for (const file of recentOnly && !mirror ? files.slice(-3) : files) {
        const date = file.name.slice(0, -extension.length), raw = await readFile(join(dir, file.name), 'utf8');
        if (!mirror) {
            rows.push({ date, content: raw });
            continue;
        }
        const v = JSON.parse(raw);
        if (!v || v.schemaVersion !== 1 || v.date !== date || typeof v.content !== 'string' || v.sourceSha256 !== hash(v.content))
            throw new Error(`Invalid mirror: ${file.name}`);
        const original = await readFile(join(base, 'logs', date + '.md'), 'utf8');
        if (hash(original) !== v.sourceSha256)
            throw new Error(`Stale mirror: ${file.name}; run --sync-mirrors`);
        rows.push({ date, content: v.content });
    }
    // A missing projection must not silently omit a primary log.
    if (!mirror)
        return rows;
    const primary = await readDailySources(base);
    if (JSON.stringify(primary.map(r => r.date)) !== JSON.stringify(rows.map(r => r.date)))
        throw new Error('Incomplete mirrors; run --sync-mirrors');
    return rows;
}
export async function syncMirrors(base) {
    const sources = await readDailySources(base), dir = join(base, 'mirror-logs');
    await mkdir(dir, { recursive: true });
    const keep = new Set(sources.map(r => r.date + '.json'));
    for (const row of sources)
        await atomicText(join(dir, row.date + '.json'), JSON.stringify({
            schemaVersion: 1, ...row, sourceSha256: hash(row.content),
        }, null, 2) + '\n');
    for (const file of await readdir(dir, { withFileTypes: true }))
        if (file.isFile() && file.name.endsWith('.json') && isDailyDate(file.name.slice(0, -5)) && !keep.has(file.name))
            await unlink(join(dir, file.name));
    const manifest = join(dir, 'manifest.json');
    await atomicText(manifest, JSON.stringify({ schemaVersion: 1, dates: sources.map(r => r.date) }, null, 2) + '\n');
    return manifest;
}

import { hostname } from 'node:os';
import { randomUUID } from 'node:crypto';
import { link, mkdir, open, readFile, unlink } from 'node:fs/promises';
import { join } from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';
async function optional(path) {
    try {
        return await readFile(path, 'utf8');
    }
    catch (e) {
        if (e.code === 'ENOENT')
            return null;
        throw e;
    }
}
function owner(text) {
    let v;
    try {
        v = JSON.parse(text);
    }
    catch {
        throw new Error('Log write locked: invalid owner; inspect lock manually');
    }
    if (!v || !Number.isSafeInteger(v.pid) || v.pid <= 0 || typeof v.host !== 'string' || typeof v.token !== 'string')
        throw new Error('Log write locked: invalid owner; inspect lock manually');
    return v;
}
function dead(v) {
    if (v.host !== hostname())
        return false;
    try {
        process.kill(v.pid, 0);
        return false;
    }
    catch (e) {
        if (e.code === 'ESRCH')
            return true;
        if (e.code === 'EPERM')
            return false;
        throw e;
    }
}
async function tryLink(from, to) {
    try {
        await link(from, to);
        return true;
    }
    catch (e) {
        if (e.code === 'EEXIST')
            return false;
        throw e;
    }
}
async function release(path, token) {
    const text = await optional(path);
    if (text === null || owner(text).token !== token)
        throw new Error('Log write lock ownership changed; preserve for inspection');
    await unlink(path);
}
/** Shared by memo and mobile import. Only demonstrably dead local owners are recovered. */
export async function withLogLock(base, operation, timeoutMs = 5000) {
    const dir = join(base, 'logs');
    await mkdir(dir, { recursive: true });
    const lock = join(dir, '.log-write.lock'), reaper = lock + '.recovery';
    const identity = { pid: process.pid, host: hostname(), token: randomUUID() };
    const temp = join(dir, `.log-owner-${identity.token}.tmp`);
    const handle = await open(temp, 'wx');
    try {
        await handle.writeFile(JSON.stringify(identity) + '\n');
        await handle.sync();
    }
    finally {
        await handle.close();
    }
    let acquired = false;
    try {
        const deadline = Date.now() + timeoutMs;
        do {
            if (await tryLink(temp, lock)) {
                acquired = true;
                break;
            }
            const text = await optional(lock);
            if (text !== null && dead(owner(text))) {
                if (await tryLink(temp, reaper)) {
                    try {
                        const current = await optional(lock);
                        // Re-read under a single recovery owner. Another contender may have
                        // already replaced the stale lock with a live one.
                        if (current === text && dead(owner(current)))
                            await unlink(lock);
                    }
                    finally {
                        await release(reaper, identity.token);
                    }
                    continue;
                }
                const guard = await optional(reaper);
                if (guard !== null && dead(owner(guard)))
                    throw new Error('Log write locked: interrupted recovery requires manual inspection');
            }
            if (Date.now() >= deadline)
                throw new Error('Log write locked: another writer is active or owner cannot be verified');
            await delay(20);
        } while (true);
        // Honour the previous release's import lock during migration too.
        const legacy = join(dir, '.mobile-import.lock'), text = await optional(legacy);
        if (text !== null) {
            let v;
            try {
                v = JSON.parse(text);
            }
            catch {
                throw new Error('Mobile import locked: invalid legacy owner');
            }
            if (!v || !Number.isSafeInteger(v.pid) || v.pid <= 0 || !dead({ pid: v.pid, host: hostname(), token: '' }))
                throw new Error('Mobile import locked: legacy owner is active or invalid');
            await unlink(legacy);
        }
        return await operation();
    }
    finally {
        if (acquired)
            await release(lock, identity.token);
        await unlink(temp).catch(e => { if (e.code !== 'ENOENT')
            throw e; });
    }
}

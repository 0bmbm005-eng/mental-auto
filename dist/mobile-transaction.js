import { readFile, unlink } from 'node:fs/promises';
import { join } from 'node:path';
import { atomicText, isDailyDate } from './mirrors.js';
export async function optionalText(path) {
    try {
        return await readFile(path, 'utf8');
    }
    catch (error) {
        if (error.code === 'ENOENT')
            return null;
        throw error;
    }
}
const pendingPath = (base) => join(base, 'logs', '.mobile-import-pending.json');
export async function recoverMobileTransaction(base, dryRun = false) {
    const text = await optionalText(pendingPath(base));
    if (text === null)
        return;
    if (dryRun)
        throw new Error('Pending mobile import; run import without --dry-run to recover');
    const v = JSON.parse(text);
    if (!v || v.schemaVersion !== 1 || typeof v.date !== 'string' || !isDailyDate(v.date) ||
        ![v.beforeLog, v.beforeHistory].every(s => s === null || typeof s === 'string') ||
        typeof v.afterLog !== 'string' || typeof v.afterHistory !== 'string')
        throw new Error('Invalid pending mobile import');
    const nextHistory = JSON.parse(v.afterHistory);
    if (!nextHistory || nextHistory.schemaVersion !== 1 || !Array.isArray(nextHistory.entries) ||
        !nextHistory.entries.every((e) => e &&
            typeof e.date === 'string' && isDailyDate(e.date) && typeof e.sha256 === 'string' && /^[a-f0-9]{64}$/.test(e.sha256)))
        throw new Error('Invalid pending mobile import history');
    const log = join(base, 'logs', v.date + '.md'), history = join(base, 'logs', '.mobile-import-history.json');
    // Check both before changing either; never overwrite unrelated edits made after interruption.
    const currentLog = await optionalText(log), currentHistory = await optionalText(history);
    if (![v.beforeLog, v.afterLog].includes(currentLog) || ![v.beforeHistory, v.afterHistory].includes(currentHistory))
        throw new Error('Pending mobile import conflicts with edited log/history; preserve journal for manual reconciliation');
    if (currentLog !== v.afterLog)
        await atomicText(log, v.afterLog);
    if (currentHistory !== v.afterHistory)
        await atomicText(history, v.afterHistory);
    await unlink(pendingPath(base));
}
export async function commitMobileTransaction(base, date, beforeLog, afterLog, afterHistory) {
    const beforeHistory = await optionalText(join(base, 'logs', '.mobile-import-history.json'));
    if (await optionalText(pendingPath(base)) !== null)
        throw new Error('Mobile import transaction already pending');
    const pending = { schemaVersion: 1, date, beforeLog, afterLog, beforeHistory, afterHistory };
    await atomicText(pendingPath(base), JSON.stringify(pending) + '\n');
    await recoverMobileTransaction(base);
}

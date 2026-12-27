import { open, unlink } from 'node:fs/promises';
/** Exclusive creation prevents accidental replacement of an existing report or source. */
export async function writeQuoteReviewReport(path, report) {
    const payload = JSON.stringify(report, null, 2) + '\n';
    const file = await open(path, 'wx', 0o600);
    try {
        await file.writeFile(payload, 'utf8');
    }
    catch (error) {
        await file.close().catch(() => { });
        await unlink(path).catch(() => { });
        throw error;
    }
    await file.close();
}

import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
const run = promisify(execFile), root = new URL('integration/', import.meta.url);
await mkdir(root, { recursive: true });
const save = (name, value) => writeFile(new URL(name, root), JSON.stringify(value, null, 2) + '\n', { flag: 'wx' });
const source = '港で荷物を運ぶ人を見た。', start = Array.from(source.slice(0, source.indexOf('人'))).length;
await save('sources.json', [{ caseId: 'cli-scope', source, target: { mentionId: 'person', coreQuote: '人', start, end: start + 1 } }]);
for (const [id, args] of [
  ['scope', ['dist/index.js', '--select-modifiers', fileURLToPath(new URL('sources.json', root)), '--review-selection', '--run-selection']],
  ['advice', ['scripts/audit-advice.mjs', 'test/fixtures/advice-audit/input.json', 'test/fixtures/advice-audit/output.json', '--run']],
]) {
  await save(`${id}.attempt.json`, { args, startedAt: new Date().toISOString() });
  let result;
  try { const r = await run(process.execPath, args, { timeout: 600_000, maxBuffer: 4 * 1024 * 1024 }); result = { exitCode: 0, ...r }; }
  catch (e) { result = { exitCode: e.code, stdout: e.stdout ?? '', stderr: e.stderr ?? '', error: String(e) }; }
  try { result.parsed = JSON.parse(result.stdout); } catch {}
  await save(`${id}.result.json`, result);
  console.log(JSON.stringify({ id, exitCode: result.exitCode, status: id === 'scope' ? result.parsed?.[0]?.status : result.parsed?.status, groups: result.parsed?.groups }));
}

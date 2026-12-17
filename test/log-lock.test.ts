import { spawn, execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { mkdtemp, mkdir, readFile, writeFile, rm, stat } from 'node:fs/promises';
import { tmpdir, hostname } from 'node:os';
import { join, resolve } from 'node:path';
import { once } from 'node:events';
import { afterEach, expect, it } from 'vitest';
import { withLogLock } from '../src/log-lock.js';
import { writeLogFile, renderLog } from '../src/index.js';

const dirs: string[] = []; const run = promisify(execFile);
async function base() { const dir = await mkdtemp(join(tmpdir(), 'mental-lock-')); dirs.push(dir); await mkdir(join(dir, 'logs')); return dir; }
afterEach(async () => { await Promise.all(dirs.splice(0).map(p => rm(p, { recursive: true, force: true }))); });
it('serializes real memo and mobile CLI processes without losing entries', async () => {
  const dir = await base(), cli = resolve('src/index.ts'), jobs = [];
  const expected = Array.from({ length: 8 }, (_, i) => `unique-memo-${i}`);
  for (const memo of expected) jobs.push(run(process.execPath, ['--import', 'tsx', cli, '--output-dir', dir, '--date', '2026-11-29', memo], { timeout: 20000 }));
  for (let i = 0; i < 2; i++) {
    const inbox = join(dir, `inbox${i}`); await mkdir(inbox); const file = join(inbox, '2026-11-29.md');
    await writeFile(file, `unique-mobile-${i}`); expected.push(`unique-mobile-${i}`);
    jobs.push(run(process.execPath, ['--import', 'tsx', cli, '--output-dir', dir, '--import-mobile', file], { timeout: 20000 }));
  }
  await Promise.all(jobs);
  const text = await readFile(join(dir, 'logs/2026-11-29.md'), 'utf8');
  for (const memo of expected) expect(text.split(memo)).toHaveLength(2);
  const history = JSON.parse(await readFile(join(dir, 'logs/.mobile-import-history.json'), 'utf8'));
  expect(history.entries).toHaveLength(2);
}, 25000);
it('recovers a published lock after its actual owner is killed', async () => {
  const dir = await base();
  const child = spawn(process.execPath, ['--import', 'tsx', '--input-type=module', '-e',
    `import {withLogLock} from ${JSON.stringify(new URL('../src/log-lock.ts', import.meta.url).href)}; await withLogLock(process.argv[1],async()=>{console.log('ready'); await new Promise(()=>{});});`, dir], { stdio: ['ignore', 'pipe', 'pipe'] });
  try {
    await new Promise<void>((ok, reject) => { child.stdout.on('data', b => { if (String(b).includes('ready')) ok(); }); child.on('error', reject); child.on('exit', code => reject(new Error(`holder exited: ${code}`))); });
    const exited = once(child, 'exit'); child.kill('SIGKILL'); await exited;
    await writeLogFile('2026-11-29', renderLog('recovered', '2026-11-29'), dir);
    expect(await readFile(join(dir, 'logs/2026-11-29.md'), 'utf8')).toContain('recovered');
  } finally { child.kill('SIGKILL'); }
}, 10000);
it('preserves live, foreign and malformed owners and never runs the mutation', async () => {
  const dir = await base(); let calls = 0;
  for (const value of [{ pid: process.pid, host: hostname(), token: 'live' }, { pid: 1, host: 'another-host', token: 'foreign' }, {}]) {
    const text = JSON.stringify(value); await writeFile(join(dir, 'logs/.log-write.lock'), text);
    await expect(withLogLock(dir, async () => { calls++; }, 1)).rejects.toThrow('locked');
    expect(await readFile(join(dir, 'logs/.log-write.lock'), 'utf8')).toBe(text);
  }
  expect(calls).toBe(0);
});
it('preserves existing private file permissions during atomic appends', async () => {
 const dir=await base(), file=join(dir,'logs/2026-11-29.md');
 await writeFile(file,'# 2026-11-29\n\nprivate\n',{mode:0o600});
 await writeLogFile('2026-11-29',renderLog('append','2026-11-29'),dir);
 expect((await stat(file)).mode&0o777).toBe(0o600);
});

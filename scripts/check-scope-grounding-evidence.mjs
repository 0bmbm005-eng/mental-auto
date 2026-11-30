/** Replay historical evidence with its frozen bridge, keeping current v14 intact. */
import { cp, mkdir, mkdtemp, readFile, rm, symlink, writeFile } from 'node:fs/promises';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { createHash } from 'node:crypto';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';
const repo = fileURLToPath(new URL('../', import.meta.url));
const historical = join(repo, 'docs/evidence/scope-grounding-2026-11-29');
const snapshot = await readFile(join(repo, 'docs/evidence/evaluation-recovery-2026-11-30/generate_candidates.v13.snapshot.py'));
const adoption = JSON.parse(await readFile(join(historical, 'adoption.json'), 'utf8'));
assert.equal(createHash('sha256').update(snapshot).digest('hex'), adoption.files['src/generate_candidates.py'], 'Historical bridge snapshot changed');
const root = await mkdtemp(join(tmpdir(), 'mental-scope-history-'));
try {
  await mkdir(join(root, 'src'));
  await mkdir(join(root, 'docs/evidence'), { recursive: true });
  await cp(historical, join(root, 'docs/evidence/scope-grounding-2026-11-29'), { recursive: true });
  await writeFile(join(root, 'package.json'), '{"type":"module"}\n');
  await writeFile(join(root, 'src/generate_candidates.py'), snapshot);
  for (const [source, target] of [
    ['src/candidate_generation', 'src/candidate_generation'],
    ['docs/evidence/ud-candidate-eval-2026-11-29', 'docs/evidence/ud-candidate-eval-2026-11-29'],
    ['test', 'test'], ['dist', 'dist'],
  ]) await symlink(join(repo, source), join(root, target), 'dir');
  const { stdout } = await promisify(execFile)(process.execPath, [join(root, 'docs/evidence/scope-grounding-2026-11-29/verify.mjs')],
    { timeout: 120_000, maxBuffer: 8 * 1024 * 1024 });
  process.stdout.write(stdout);
  console.log('Historical v13 bridge replayed in isolation; current generation is checked separately by test:candidates.');
} finally { await rm(root, { recursive: true, force: true }); }

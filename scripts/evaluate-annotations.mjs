import { readFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { evaluateAnnotationPacket } from '../dist/annotation-evaluation.js';
import { createEvaluationTraffic } from '../dist/ollama-evaluation-log.js';
try {
  const [packet, outputDir, ...flags] = process.argv.slice(2);
  if (!packet || !outputDir || flags.length > 1 || (flags.length && flags[0] !== '--run'))
    throw new Error('Usage: npm run evaluate:annotations -- PACKET.json NEW_OUTPUT_DIR [--run]');
  const run = flags[0] === '--run';
  const traffic = run ? createEvaluationTraffic(join(homedir(), '.ollama/logs/server.log'), undefined, join(homedir(), '.ollama/logs/codex-proxy.log')) : undefined;
  const manifest = await evaluateAnnotationPacket(await readFile(packet, 'utf8'), outputDir,
    { run, traffic, progress: message => console.error(message) });
  console.log(JSON.stringify(manifest, null, 2));
  if (manifest.status === 'failed') process.exitCode = 1;
  else if (['blocked', 'invalid'].includes(manifest.status)) process.exitCode = 2;
} catch (error) { console.error(String(error)); process.exitCode = 1; }

import { readFile } from 'node:fs/promises';
import { auditAdvice } from '../dist/advice-audit.js';
import { reviewCoverage } from '../dist/coverage-review.js';

try {
  const args = process.argv.slice(2);
  if (args.length < 2 || args.slice(2).some(a => !['--run', '--coverage'].includes(a)) || new Set(args.slice(2)).size !== args.length - 2) throw new Error('Usage: npm run audit:advice -- INPUT.json OUTPUT.json [--run] [--coverage]');
  const input = JSON.parse(await readFile(args[0], 'utf8')), output = await readFile(args[1], 'utf8');
  const report = await auditAdvice(input, output, args.includes('--run'));
  const coverage = args.includes('--coverage') ? await reviewCoverage(input, output, args.includes('--run')) : null;
  console.log(JSON.stringify(coverage ? { ...report, semanticCoverage: coverage } : report, null, 2));
  if (report.status === 'reviewed') {
    if (report.groups.some(g => g.verdict === 'error')) process.exitCode = 1;
    else if (report.groups.some(g => g.verdict !== 'supported')) process.exitCode = 2;
  }
  if (coverage?.status === 'reviewed') {
    if (coverage.results.some(r => r.status === 'error')) process.exitCode = 1;
    else if (process.exitCode !== 1 && coverage.results.some(r => r.status === 'reviewed' && (r.omitted.length || r.uncertain.length))) process.exitCode = 2;
  }
} catch (error) { console.error(String(error)); process.exitCode = 1; }

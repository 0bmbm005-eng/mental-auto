import { readFile } from 'node:fs/promises';
import { scoreAnnotationEvaluation } from '../dist/annotation-evaluation.js';
try {
  const [directory, review, ...extra] = process.argv.slice(2);
  if (!directory || !review || extra.length) throw new Error('Usage: npm run score:evaluation -- RUN_DIR REVIEW.json');
  const result = await scoreAnnotationEvaluation(directory, JSON.parse(await readFile(review, 'utf8')));
  if (result.transport !== 'ollama') throw new Error('Injected transport is test data; no live model evaluation report produced');
  console.log(JSON.stringify(result, null, 2));
  if (result.needsReview) process.exitCode = 2;
} catch (error) { console.error(String(error)); process.exitCode = 1; }

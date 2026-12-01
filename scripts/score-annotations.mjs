import { readFile } from 'node:fs/promises';
import { scoreAnnotationSelections } from '../dist/annotation-score.js';
import { compareDecoratedSelections } from '../dist/annotation-decoration.js';
try {
  const [packet, review, output, ...extra] = process.argv.slice(2);
  if (!packet || !review || !output || extra.length && (extra.length !== 2 || extra[0] !== '--decorations' || !extra[1])) throw new Error('Usage: npm run score:annotations -- INPUTS.json REVIEW.json PIPELINE_OUTPUT.json [--decorations POLICY.json]');
  const [packetText, reviewText, outputText] = await Promise.all([packet, review, output].map(path => readFile(path, 'utf8')));
  const result = scoreAnnotationSelections(packetText, JSON.parse(reviewText), JSON.parse(outputText));
  if (extra.length) result.decorationComparison = compareDecoratedSelections(packetText, result, JSON.parse(await readFile(extra[1], 'utf8')));
  console.log(JSON.stringify(result, null, 2));
  if (result.needsReview) process.exitCode = 2;
} catch (error) { console.error(String(error)); process.exitCode = 1; }

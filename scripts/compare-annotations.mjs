import { readFile } from 'node:fs/promises';
import { compareAnnotationReviews } from '../dist/annotation-review.js';
try {
 const [packet, ...paths] = process.argv.slice(2);
 if (!packet || paths.length < 2) throw new Error('Usage: npm run compare:annotations -- INPUTS.json REVIEW_A.json REVIEW_B.json [...]');
 const result = compareAnnotationReviews(await readFile(packet, 'utf8'), await Promise.all(paths.map(async p => JSON.parse(await readFile(p, 'utf8')))));
 console.log(JSON.stringify(result,null,2)); if (result.needsReview) process.exitCode = 2;
} catch (e) { console.error(String(e)); process.exitCode = 1; }

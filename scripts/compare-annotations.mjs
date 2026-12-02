import { readFile } from 'node:fs/promises';
import { compareAnnotationReviews } from '../dist/annotation-review.js';
import { compareDecoratedReviews } from '../dist/annotation-decoration.js';
try {
 const [packet, ...paths] = process.argv.slice(2);
 const flag=paths.indexOf('--decorations');
 let policyPath;
 if(flag!==-1){if(flag!==paths.length-2||!paths[flag+1])throw Error('Expected --decorations POLICY.json at the end');policyPath=paths[flag+1];paths.splice(flag);}
 if (!packet || paths.length < 2) throw new Error('Usage: npm run compare:annotations -- INPUTS.json REVIEW_A.json REVIEW_B.json [...]');
 const packetText=await readFile(packet,'utf8'), reviews=await Promise.all(paths.map(async p=>JSON.parse(await readFile(p,'utf8'))));
 const result = compareAnnotationReviews(packetText,reviews);
 if(policyPath)result.decorationComparison=compareDecoratedReviews(packetText,reviews,JSON.parse(await readFile(policyPath,'utf8'))).decorationComparison;
 console.log(JSON.stringify(result,null,2)); if (result.needsReview) process.exitCode = 2;
} catch (e) { console.error(String(e)); process.exitCode = 1; }

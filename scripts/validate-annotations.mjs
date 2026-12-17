import {readFile} from 'node:fs/promises';
import {validateAnnotationReview} from '../dist/annotation-review.js';
try {
 const [packet,review,...extra]=process.argv.slice(2);
 if(!packet||!review||extra.length)throw new Error('Usage: npm run validate:annotations -- INPUTS.json REVIEW.json');
 const result=validateAnnotationReview(await readFile(packet,'utf8'),JSON.parse(await readFile(review,'utf8')));
 console.log(JSON.stringify(result,null,2));if(result.needsReview)process.exitCode=2;
}catch(error){console.error(String(error));process.exitCode=1;}

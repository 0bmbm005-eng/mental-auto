import {readFile} from 'node:fs/promises';
import {evaluateCollection} from '../dist/collection-evaluation.js';
try{
 const [packet,collection,...extra]=process.argv.slice(2);
 if(!packet||!collection||extra.length&&(extra.length!==2||extra[0]!=='--model-output'))throw Error('Usage: npm run compare:collection -- INPUTS.json COLLECTION.json [--model-output PIPELINE.json]');
 const result=evaluateCollection(await readFile(packet,'utf8'),JSON.parse(await readFile(collection,'utf8')),extra.length?JSON.parse(await readFile(extra[1],'utf8')):undefined);
 console.log(JSON.stringify(result,null,2));
}catch(error){console.error(String(error));process.exitCode=1;}

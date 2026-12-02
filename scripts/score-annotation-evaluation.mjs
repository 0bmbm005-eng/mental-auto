import { readFile } from 'node:fs/promises';
import { scoreAnnotationEvaluation } from '../dist/annotation-evaluation.js';
import { compareDecoratedSelections } from '../dist/annotation-decoration.js';
import { join } from 'node:path';
try {
  const [directory, review, ...extra] = process.argv.slice(2);
  if (!directory || !review || extra.length && (extra.length !== 2 || extra[0] !== '--decorations' || !extra[1])) throw new Error('Usage: npm run score:evaluation -- RUN_DIR REVIEW.json [--decorations POLICY.json]');
  const result = await scoreAnnotationEvaluation(directory, JSON.parse(await readFile(review, 'utf8')));
  if (result.transport !== 'ollama') throw new Error('Injected transport is test data; no live model evaluation report produced');
  if(extra.length){
    const packetText=await readFile(join(directory,'packet.json'),'utf8'),policy=JSON.parse(await readFile(extra[1],'utf8'));
    const trials=result.trials.map(t=>compareDecoratedSelections(packetText,t,policy));
    const cases=trials[0].cases.map((row,i)=>({caseId:row.caseId,decision:row.decision,outcomes:trials.map(t=>t.cases[i].outcome),
      allTrialsMatch:row.determinate&&trials.every(t=>t.cases[i].outcome==='match'),
      allTrialsAlternativeMatch:row.decision==='ambiguous'&&trials.every(t=>t.cases[i].outcome==='ambiguous-alternative-match')}));
    result.decorationComparison={trials,cases,summary:{determinate:trials[0].summary.determinate,passedAllThree:cases.filter(c=>c.allTrialsMatch).length,
      matchedTrials:trials.reduce((n,t)=>n+t.summary.matched,0),ambiguous:trials[0].summary.ambiguous,ambiguousPassedAllThree:cases.filter(c=>c.allTrialsAlternativeMatch).length}};
  }
  console.log(JSON.stringify(result, null, 2));
  if (result.needsReview) process.exitCode = 2;
} catch (error) { console.error(String(error)); process.exitCode = 1; }

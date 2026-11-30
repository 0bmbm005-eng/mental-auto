/** Offline metamorphic checks; never claims model accuracy. */
import { readFile } from 'node:fs/promises';
import { generateCandidates } from '../dist/candidate-pipeline.js';
import { bindPositionedSelection, parsePositionedSelection } from '../dist/positional-selection.js';
import { focusSelection, restoreSelection } from '../dist/selection-context.js';
const fixtures=JSON.parse(await readFile(new URL('../test/fixtures/candidate-selection/positioned.json',import.meta.url),'utf8'));
const inputs=fixtures.map(({request})=>{
 const prefix='別の記録です。\n'.repeat(100)+request.source+'\n';
 const offset=Array.from(prefix).length;
 return {caseId:request.caseId,source:prefix+request.source,target:{...request.target,start:request.target.start+offset,end:request.target.end+offset}};
});
const rows=await generateCandidates(inputs);
for(let i=0;i<rows.length;i++){
 const input=inputs[i],gold=fixtures[i].expected;
 const shift=input.target.start-fixtures[i].request.target.start;
 const candidates=rows[i].candidates.map(({quote,start,end},j)=>({quote,start,end,candidateId:'renamed-'+(97-j)}));
 const bound=bindPositionedSelection({...input,candidates});
 const selected=candidates.find(c=>c.start===gold.start+shift&&c.end===gold.end+shift&&c.quote===gold.selectedQuote);
 if(!selected)throw new Error('Long/repeated source lost candidate '+input.caseId);
 const content=JSON.stringify({caseId:bound.caseId,mentionId:bound.target.mentionId,candidateId:selected.candidateId,requestId:bound.requestId});
 const output=parsePositionedSelection(bound,content);
 if(output.start!==gold.start+shift||output.end!==gold.end+shift)throw new Error('Wrong repeated position');
 const focused=focusSelection(bound),rank=candidates.indexOf(selected);
 const reply=JSON.stringify({caseId:focused.focused.caseId,mentionId:focused.focused.target.mentionId,requestId:focused.focused.requestId,candidateId:focused.focused.candidates[rank].candidateId});
 const restored=restoreSelection(focused,reply);
 if(restored.start!==output.start||restored.end!==output.end||restored.candidateId!==selected.candidateId)throw new Error('Focused restoration changed original position');
 const original=focusSelection(fixtures[i].request).focused;
 if(JSON.stringify(focused.focused)!==JSON.stringify(original))throw new Error('Surrounding text or ID leaked into focused input');
}
console.log(`Long source, repeated quote positions and renamed IDs passed (${rows.length} cases, no model calls)`);

import {readFile,writeFile} from 'node:fs/promises';
import {parsePositionedSelection} from '../../../dist/positional-selection.js';
const root=new URL('./',import.meta.url),read=async name=>JSON.parse(await readFile(new URL(name,root),'utf8'));
const requests=await read('requests.json'), rounds=await read('rounds.json');
const fixtures=JSON.parse(await readFile(new URL('../../../test/fixtures/candidate-selection/positioned.json',root),'utf8'));
const rows=[];const intervals=[];
for(const round of rounds){
 const metas=[];
 for(const name of round.files){
  const response=await read(`responses/${name}.response.json`),meta=await read(`responses/${name}.meta.json`);
  const request=JSON.parse(requests[meta.caseId].messages[1].content);
  const result=parsePositionedSelection(request,response.message.content),expected=fixtures.find(f=>f.request.caseId===meta.caseId).expected;
  rows.push({name,completed:response.done&&response.done_reason==='stop',pass:result.start===expected.start&&result.end===expected.end&&result.selectedQuote===expected.selectedQuote});metas.push(meta);
 }
 const overlapSeconds=Math.max(0,(Math.min(...metas.map(m=>Date.parse(m.receivedUTC)))-Math.max(...metas.map(m=>Date.parse(m.sentUTC))))/1000);
 intervals.push({round:round.index,concurrency:round.concurrency,overlapSeconds});
}
const stats=concurrency=>{const values=rounds.filter(r=>r.concurrency===concurrency).map(r=>r.elapsedSeconds).sort((a,b)=>a-b);return {values,median:values[1],range:values.at(-1)-values[0]};};
const serial=stats(1),parallel=stats(2),log=await readFile(new URL('temporary-server.raw.log',root),'utf8');
const active=new Set();let maxSlots=0;
for(const line of log.split('\n')){
 const start=line.match(/slot launch_slot_.*id\s+(\d+).*processing task/),end=line.match(/slot\s+release: id\s+(\d+).*stop processing/);
 if(start)active.add(start[1]);if(end)active.delete(end[1]);maxSlots=Math.max(maxSlots,active.size);
}
const allPassed=rows.every(r=>r.pass&&r.completed),difference=serial.median-parallel.median;
const summary={measuredRequests:rows.length,allPassed,serial,parallel,medianDifferenceSeconds:difference,medianReductionPercent:100*difference/serial.median,maximumOverlappingServerSlots:maxSlots,intervals,adoptionConditionsPassed:allPassed&&difference>Math.max(serial.range,parallel.range)&&maxSlots>=2,scope:'Two fixed short inputs, same server settings, three rounds per mode; no general throughput claim. Production CLI retains serial pending larger representative evaluation.',planClarification:'Legacy serial:true/repetitions:1/warmups:0 metadata fields conflict with the explicit schedule; worker.py executed schedule [1,2,2,1,1,2], two warmups and maxRequests14. Original plan preserved.',rows};
await writeFile(new URL('summary.json',root),JSON.stringify(summary,null,2)+'\n');
console.log(JSON.stringify({allPassed,serial,parallel,maxSlots,adoptionConditionsPassed:summary.adoptionConditionsPassed}));

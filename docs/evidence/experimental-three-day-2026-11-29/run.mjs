import { mkdtemp, mkdir, writeFile, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import { runCli } from '../../../dist/index.js';
const root=new URL('./',import.meta.url);
const specs=[
 {id:'correct-reference',days:['窓を拭いた。床を掃いた。','窓を拭いた、というのは訂正。玄関の鏡を拭いた。','昨日と同じ鏡を拭いた。床を掃いた。'],expected:[{summary:'玄関の鏡を拭く',evidenceDates:['2026-11-21','2026-11-22']},{summary:'床を掃く',evidenceDates:['2026-11-20','2026-11-22']}]},
 {id:'negation-alias',days:['寝室の棚を拭いた。台所の流しを洗った。','寝室の棚は拭かなかった。キッチンのシンクを洗った。','寝室の棚を拭いた。台所の流しを洗った。'],expected:[{summary:'寝室の棚を拭く',evidenceDates:['2026-11-20','2026-11-22']},{summary:'台所の流しを洗う',evidenceDates:['2026-11-20','2026-11-21','2026-11-22']}]},
 {id:'ambiguous-reference',days:['玄関の鏡を拭いた。居間の鏡を拭いた。','昨日と同じ鏡を拭いた。','昨日と同じ鏡を拭いた。'],expected:[]},
 {id:'matching-failure',failMatches:true,days:['窓を拭いた。居間の机を拭いた。','窓を拭いた。リビングの机を拭いた。','寝室の机を拭いた。'],expected:[{summary:'窓を拭く',evidenceDates:['2026-11-20','2026-11-21']}]},
];
await mkdir(new URL('responses/',root));
await writeFile(new URL('specs.json',root),JSON.stringify(specs,null,2)+'\n');
await writeFile(new URL('freeze.json',root),JSON.stringify({timeUTC:new Date().toISOString(),specsSha256:createHash('sha256').update(await readFile(new URL('specs.json',root))).digest('hex'),runSha256:createHash('sha256').update(await readFile(new URL('run.mjs',root))).digest('hex'),annotation:'Synthetic author labels, each scenario once; failure injected only for optional pair comparisons'},null,2)+'\n');
const fetchImpl=globalThis.fetch; let current, count=0;
globalThis.fetch=async (url,options)=>{
 const request=JSON.parse(options.body); const id=current.id+'-'+String(++count).padStart(2,'0');
 await writeFile(new URL('responses/'+id+'.request.json',root),JSON.stringify(request,null,2)+'\n');
 if(current.failMatches&&request.format?.properties?.decision){
  await writeFile(new URL('responses/'+id+'.error.txt',root),'Injected optional matching transport failure\n');throw new Error('Injected optional matching failure');
 }
 const start=performance.now(),response=await fetchImpl(url,options),raw=await response.text();
 await writeFile(new URL('responses/'+id+'.response.json',root),raw);
 await writeFile(new URL('responses/'+id+'.meta.json',root),JSON.stringify({status:response.status,elapsedSeconds:(performance.now()-start)/1000},null,2)+'\n');
 return new Response(raw,{status:response.status});
};
const rows=[];
const canonical=value=>JSON.stringify([...value].sort((a,b)=>a.summary.localeCompare(b.summary)));
try {
 for(const spec of specs){
  current=spec; count=0; const folder=await mkdtemp(join(tmpdir(),'mental-three-day-'));
  try {
   await mkdir(join(folder,'logs'));
   for(let i=0;i<3;i++)await writeFile(join(folder,'logs',`2026-11-${20+i}.md`),`# 2026-11-${20+i}\n\n${spec.days[i]}\n`);
   const result=await runCli(['--advice','--advice-provider','ollama','--experimental-repeated-patterns','--output-dir',folder]);
   const output=JSON.parse(result.adviceContent); const pass=canonical(output.repeatedPatterns)===canonical(spec.expected);
   rows.push({id:spec.id,pass,actual:output.repeatedPatterns,expected:spec.expected,requests:count});
   console.log(spec.id,pass?'PASS':'FAIL');
  }catch(error){rows.push({id:spec.id,pass:false,error:String(error)});console.log(spec.id,'ERROR',String(error));}
  finally{await rm(folder,{recursive:true,force:true});}
  await writeFile(new URL('summary.json',root),JSON.stringify({cases:rows.length,pass:rows.filter(r=>r.pass).length,rows},null,2)+'\n');
 }
}finally{globalThis.fetch=fetchImpl;}

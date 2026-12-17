import {readFile,writeFile,mkdir,mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';import {join} from 'node:path';import {createHash} from 'node:crypto';
import {runCli} from '../../../dist/index.js';
const root=new URL('./',import.meta.url),read=async n=>JSON.parse(await readFile(new URL(n,root),'utf8'));
if(!(await read('balanced-serial/summary.json')).adoptDaily)throw new Error('Daily adoption gate failed');
await(await fetch('http://127.0.0.1:11434/api/version')).json();
await mkdir(new URL('integration/',root));const save=async(n,v)=>writeFile(new URL('integration/'+n,root),JSON.stringify(v,null,2)+'\n');
const ground=await read('../remaining-quality-2026-11-29/grounded-spec.json'),patterns=await read('../remaining-quality-2026-11-29/pattern-specs.json');
await save('specs.json',{ground,patterns});
const hashes={};for(const n of ['integration.mjs','integration/specs.json','../../../src/index.ts'])hashes[n]=createHash('sha256').update(await readFile(new URL(n,root))).digest('hex');
await save('freeze.json',{frozenUTC:new Date().toISOString(),hashes,note:'Original integration expectations unchanged; test the adopted daily prompt in the real CLI. No retries.'});
await writeFile(new URL('integration/index.snapshot.ts',root),await readFile(new URL('../../../src/index.ts',root)));
const actualFetch=globalThis.fetch;let count=0,stage='grounded';
globalThis.fetch=async(url,init)=>{
 if(String(url)!=='http://127.0.0.1:11434/api/chat'||++count>20)throw new Error('Unexpected integration request');
 const name=String(count).padStart(2,'0')+'-'+stage;
 await save(name+'.request.json',JSON.parse(init.body));
 const response=await actualFetch(url,init),raw=await response.text();await writeFile(new URL('integration/'+name+'.response.json',root),raw);
 console.log('integration',name);return new Response(raw,{status:response.status});
};
const output={finished:false,grounded:null,patterns:[]};
async function withLogs(spec,args){const folder=await mkdtemp(join(tmpdir(),'mental-adopted-'));try{await mkdir(join(folder,'logs'));for(let i=0;i<spec.days.length;i++)await writeFile(join(folder,'logs',spec.dates[i]+'.md'),spec.days[i]);return JSON.parse((await runCli([...args,'--output-dir',folder])).adviceContent);}finally{await rm(folder,{recursive:true,force:true});}}
try{
 try{
  const result=await withLogs(ground,['--advice','--advice-provider','ollama','--grounded-advice']);await save('grounded-output.json',result);
  const p=result.repeatedPatterns;
  const coverage=ground.dates.every((date,i)=>ground.days[i].split('\n').filter(Boolean).every(quote=>result.evidence.some(e=>e.date===date&&e.quote===quote&&e.kind===(quote.includes('たい')?'wish':'action'))));
  output.grounded={pass:coverage&&p.length===1&&p[0].summary===ground.expectedPattern&&JSON.stringify(p[0].evidenceDates)===JSON.stringify(ground.dates)};
 }catch(error){output.grounded={pass:false,error:String(error)};}
 for(const spec of patterns){stage=spec.id;try{const result=await withLogs(spec,['--advice','--advice-provider','ollama','--experimental-repeated-patterns']);await save(stage+'-output.json',result);const canonical=a=>JSON.stringify([...a].sort((x,y)=>x.summary.localeCompare(y.summary)));output.patterns.push({id:spec.id,pass:canonical(result.repeatedPatterns)===canonical(spec.expected)});}catch(error){output.patterns.push({id:spec.id,pass:false,error:String(error)});}}
}finally{globalThis.fetch=actualFetch;}
output.finished=true;output.requests=count;await save('summary.json',output);console.log(JSON.stringify(output));

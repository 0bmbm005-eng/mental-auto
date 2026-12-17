import {readFile,writeFile,mkdir,mkdtemp,rm} from 'node:fs/promises';import {tmpdir} from 'node:os';import {join} from 'node:path';import {execFileSync} from 'node:child_process';import {createHash} from 'node:crypto';
import {runCli} from '../../../dist/index.js';
const root=new URL('./',import.meta.url),python=process.env.MENTAL_AUTO_PYTHON||'python3';
// Verify the configured interpreter before creating artifacts or sending logs.
if(execFileSync(python,['-c','from importlib.metadata import version; print(version("Janome"))'],{encoding:'utf8'}).trim()!=='0.5.0')throw new Error('Janome 0.5.0 required');
await(await fetch('http://127.0.0.1:11434/api/version')).json();
const specs=JSON.parse(await readFile(new URL('../remaining-quality-2026-11-29/pattern-specs.json',root),'utf8'));
await mkdir(new URL('integration-patterns/',root));const save=async(n,v)=>writeFile(new URL('integration-patterns/'+n,root),JSON.stringify(v,null,2)+'\n');
await save('specs.json',specs);const hashes={};for(const n of ['integration-patterns.mjs','integration-patterns/specs.json'])hashes[n]=createHash('sha256').update(await readFile(new URL(n,root))).digest('hex');
await save('freeze.json',{frozenUTC:new Date().toISOString(),hashes,python,note:'Previous pattern stages stopped before sending because the configured interpreter was omitted. Keep those errors and use the same original expectations with a verified interpreter; do not repeat the passed grounded stage.'});
const actualFetch=globalThis.fetch;let count=0,stage='';
globalThis.fetch=async(url,init)=>{if(String(url)!=='http://127.0.0.1:11434/api/chat'||++count>20)throw new Error('Unexpected integration request');const name=String(count).padStart(2,'0')+'-'+stage;await save(name+'.request.json',JSON.parse(init.body));const response=await actualFetch(url,init),raw=await response.text();await writeFile(new URL('integration-patterns/'+name+'.response.json',root),raw);console.log('pattern integration',name);return new Response(raw,{status:response.status});};
const results=[];
try{for(const spec of specs){stage=spec.id;const folder=await mkdtemp(join(tmpdir(),'mental-pattern-recheck-'));try{
 await mkdir(join(folder,'logs'));for(let i=0;i<spec.days.length;i++)await writeFile(join(folder,'logs',spec.dates[i]+'.md'),spec.days[i]);
 const result=JSON.parse((await runCli(['--advice','--advice-provider','ollama','--experimental-repeated-patterns','--output-dir',folder])).adviceContent);await save(stage+'-output.json',result);
 const canonical=a=>JSON.stringify([...a].sort((x,y)=>x.summary.localeCompare(y.summary)));results.push({id:stage,pass:canonical(result.repeatedPatterns)===canonical(spec.expected)});
 }catch(error){results.push({id:stage,pass:false,error:String(error)});}finally{await rm(folder,{recursive:true,force:true});}}}finally{globalThis.fetch=actualFetch;}
await save('summary.json',{finished:true,requests:count,results});console.log(results);

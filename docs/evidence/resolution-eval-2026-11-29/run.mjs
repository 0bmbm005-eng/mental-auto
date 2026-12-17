import { mkdir,readFile,writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
const root=new URL('./',import.meta.url);
const freeze=JSON.parse(await readFile(new URL('freeze.json',root)));
for(const [name,hash] of Object.entries(freeze.files)) if(createHash('sha256').update(await readFile(new URL(name,root))).digest('hex')!==hash) throw new Error('Freeze changed: '+name);
await mkdir(new URL('responses/',root));
const version=await (await fetch('http://127.0.0.1:11434/api/version')).json();
await writeFile(new URL('environment.json',root),JSON.stringify({version,startedUTC:new Date().toISOString()},null,2)+'\n');
const requests=JSON.parse(await readFile(new URL('requests.json',root)));
for(const [id,request] of Object.entries(requests)) {
 const start=performance.now(); const sentUTC=new Date().toISOString();
 const response=await fetch('http://127.0.0.1:11434/api/chat',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(request),signal:AbortSignal.timeout(240000)});
 const text=await response.text();
 await writeFile(new URL(`responses/${id}.json`,root),text);
 await writeFile(new URL(`responses/${id}.meta.json`,root),JSON.stringify({sentUTC,status:response.status,elapsedSeconds:(performance.now()-start)/1000},null,2)+'\n');
 if(!response.ok) throw new Error('HTTP '+response.status);
 console.log('received',id);
}

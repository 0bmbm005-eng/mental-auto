import { readFile,writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { buildAdviceDailyEvidence } from '../../../dist/index.js';
const root=new URL('./',import.meta.url),read=async n=>JSON.parse(await readFile(new URL(n,root)));
const freeze=await read('freeze.json');
for(const [name,hash] of Object.entries(freeze.files)) if(createHash('sha256').update(await readFile(new URL(name,root))).digest('hex')!==hash) throw new Error('Freeze changed');
const expected=await read('expected.PRIVATE.json'),rows=[];
for(const [id,gold] of Object.entries(expected)){
 const row={id,pass:false};
 try{
  const raw=await read(`responses/${id}.json`);
  if(!raw.done||raw.done_reason!=='stop') throw new Error('Incomplete response');
  const values=JSON.parse(raw.message.content);
  buildAdviceDailyEvidence({date:'2026-11-29',content:gold.content},values);
  row.structure=true; row.actual=values; row.expected=gold.expected;
  row.pass=JSON.stringify(values)===JSON.stringify(gold.expected);
 }catch(e){row.error=String(e)}
 rows.push(row);
}
const summary={cases:rows.length,pass:rows.filter(r=>r.pass).length,structure:rows.filter(r=>r.structure).length,rows};
await writeFile(new URL('summary.json',root),JSON.stringify(summary,null,2)+'\n');console.log(JSON.stringify(summary,null,2));

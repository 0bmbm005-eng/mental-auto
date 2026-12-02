/** Local file targets in current operating docs. No network or anchor validation. */
import {readFile,access} from 'node:fs/promises';
import {dirname,resolve} from 'node:path';
const files=['README.md','AGENTS.md','docs/design.md','docs/tasks.md','docs/status.md','docs/mental-auto-spec.md','docs/annotation-guide.md','docs/semantic-evaluation.md'];
let checked=0;const missing=[];
for(const file of files){
 const text=await readFile(file,'utf8');
 for(const [,raw] of text.matchAll(/\]\(([^)]+)\)/g)){
  const target=(raw.startsWith('<')?raw.slice(1,raw.indexOf('>')):raw.split(/\s+["']/)[0]).split('#')[0];
  if(!target||/^[a-z][a-z\d+.-]*:/i.test(target))continue;
  checked++;
  try{await access(resolve(dirname(file),decodeURIComponent(target)));}
  catch{missing.push(file+': '+target);}
 }
}
if(missing.length)throw new Error('Missing local documentation targets:\n'+missing.join('\n'));
console.log(`Current documentation local file links passed (${checked}; anchors and remote URLs not checked)`);

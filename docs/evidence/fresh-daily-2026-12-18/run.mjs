import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { isDeepStrictEqual } from 'node:util';
import { createEvaluationTraffic } from '../../../dist/ollama-evaluation-log.js';
import { buildAdviceDailyEvidence } from '../../../dist/index.js';
import { setTimeout as wait } from 'node:timers/promises';
const read = name => readFileSync(new URL(name, import.meta.url));
const json = name => JSON.parse(read(name));
const hash = data => createHash('sha256').update(data).digest('hex');
const plan = json('freeze.json');
for (const [file, digest] of Object.entries({...plan.hashes,'../../../src/index.ts':plan.sourceSha256})) {
  if (hash(read(file)) !== digest) throw Error(file);
}
const cases = json('cases.json'), requests = json('requests.json');
const root = process.env.HOME + '/.ollama/';
const digest = () => hash(readFileSync(root+'models/manifests/registry.ollama.ai/library/qwen3.5/9b'));
const model = digest();
if (process.argv[2] !== '--run' || !process.argv[3]) throw Error('Dedicated use required: --run NEW_DIRECTORY');
const out = process.argv[3];
mkdirSync(out,{mode:0o700});
const save = (name,value) => writeFileSync(out+'/'+name+'.json', JSON.stringify(value,null,2)+'\n',{flag:'wx'});
import { checkResult } from '../negated-inference-plan-2026-12-17/traffic.mjs';
let traffic;
const check = async n => checkResult(await traffic.check(n),traffic.audit.at(-1),n);
for (let i=0;;i++) {
  traffic = createEvaluationTraffic(root+'logs/server.log',undefined,root+'logs/codex-proxy.log');
  const reason = checkResult(await traffic.preflight(),traffic.audit.at(-1));
  if (!reason) break;
  console.log(reason,traffic.audit[0].recent?.length);
  if (i>=25 || !traffic.audit[0].recent?.length) throw Error(reason);
  await wait(15000);
}
const rows=[];
try {
  for(let trial=1;trial<=3;trial++) for(const [i,c] of cases.entries()) for(const arm of ['baseline']) {
    const body=requests[i][arm];
    if(body.model!=='qwen3.5:9b'||requests[i].id!==c.id||digest()!==model) throw Error('input changed');
    const before=await check(0);
    if(before) throw Error(before);
    const response=await fetch('http://127.0.0.1:11434/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal:AbortSignal.timeout(180000)});
    const raw=await response.text();
    save('response-'+rows.length,{trial,id:c.id,arm,status:response.status,raw});
    await wait(150);
    const after=await check(1);
    if(after) throw Error(after);
    const data=JSON.parse(raw);
    if(!response.ok||data.model!==body.model||!data.done||data.done_reason!=='stop') throw Error('Incomplete response');
    let valid=false,match=false;
    try {
      const parsed=JSON.parse(data.message.content);
      buildAdviceDailyEvidence({date:'2026-12-18',content:c.content},parsed);
      valid=true;
      match=isDeepStrictEqual(parsed,c.expected);
    } catch {}
    rows.push({trial,id:c.id,arm,valid,match});
    console.log(rows.length,c.id,arm,valid,match);
  }
  if(rows.length!==24||digest()!==model||await check(0)) throw Error('Invalid run');
  save('complete',{model,rows});
} finally { save('audit',{model,rows,audit:traffic.audit}); }

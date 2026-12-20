import { execFile, execFileSync } from 'node:child_process';
import { promisify } from 'node:util';
import { cp, mkdir, mkdtemp, readFile, writeFile, rm, symlink } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { getJstDateString } from '../dist/index.js';
const run=promisify(execFile), repo=fileURLToPath(new URL('../',import.meta.url));
const readme=await readFile(join(repo,'README.md'),'utf8');
const blocks=[...readme.matchAll(/```bash\n([\s\S]*?)```/g)].map((m,i)=>({id:i+1,line:readme.slice(0,m.index).split('\n').length,script:m[1],heading:[...readme.slice(0,m.index).matchAll(/^## (.+)$/gm)].at(-1)?.[1]??''}));
const root=await mkdtemp(join(tmpdir(),'mental-readme-')), work=join(root,'mental-auto'),bin=join(root,'bin'),trace=join(root,'trace.jsonl');
const real=name=>execFileSync('/bin/sh',['-c',`command -v ${name}`],{encoding:'utf8'}).trim();
const python=process.env.MENTAL_AUTO_PYTHON?resolve(process.env.MENTAL_AUTO_PYTHON):real('python3');
const results=[];
try{
 await mkdir(work);await mkdir(bin);await writeFile(trace,'');
 for(const p of ['src','dist','test','scripts','package.json','package-lock.json','tsconfig.json','AGENTS.md','README.md'])await cp(join(repo,p),join(work,p),{recursive:true});
 await symlink(join(repo,'node_modules'),join(work,'node_modules'),'dir');await symlink(join(repo,'docs'),join(work,'docs'),'dir');
 const env={...process.env,PATH:bin+':'+process.env.PATH,MENTAL_README_NODE:process.execPath,MENTAL_README_NPM:real('npm'),MENTAL_README_GIT:real('git'),MENTAL_README_PYTHON:python,MENTAL_README_SHIM:join(work,'scripts/readme-command-shim.mjs'),MENTAL_README_TRACE:trace,MENTAL_AUTO_PYTHON:python,NODE_OPTIONS:`--import=${join(work,'scripts/readme-fetch-fixture.mjs')}`,GIT_CONFIG_GLOBAL:'/dev/null',GIT_CONFIG_NOSYSTEM:'1'};
 for(const tool of ['npm','npx','git','python3','ollama'])await writeFile(join(bin,tool),`#!/bin/sh\nexec "$MENTAL_README_NODE" "$MENTAL_README_SHIM" ${tool} "$@"\n`,{mode:0o755});
 await writeFile(join(bin,'mental-auto'),'#!/bin/sh\nexec "$MENTAL_README_NODE" "$MENTAL_README_CLI" "$@"\n',{mode:0o755});env.MENTAL_README_CLI=join(work,'dist/index.js');
 await run(process.execPath,[join(work,'node_modules/typescript/bin/tsc'),'-p','tsconfig.json'],{cwd:work,env});
 await run(env.MENTAL_README_GIT,['init','-q'],{cwd:work,env});
 await run(env.MENTAL_README_GIT,['add','src','dist','scripts','test','README.md','AGENTS.md','package.json','package-lock.json','tsconfig.json'],{cwd:work,env});
 await run(env.MENTAL_README_GIT,['-c','user.name=Docs Test','-c','user.email=docs@example.invalid','commit','--allow-empty','-qm','fixture'],{cwd:work,env});
 for(const block of blocks){
  await run('/bin/bash',['-n','-c',block.script],{env});
  for(const p of ['logs','mirror-logs','mobile-inbox','tmp','monthly-summary','weekly-summary'])await rm(join(work,p),{recursive:true,force:true});
  await mkdir(join(work,'logs'));await mkdir(join(work,'tmp/logs'),{recursive:true});await mkdir(join(work,'mobile-inbox'));
  const dates=new Set(['2026-03-26','2026-07-01','2026-11-27','2026-11-28',getJstDateString()]);
  for(const date of dates)await writeFile(join(work,'logs',date+'.md'),`# ${date}\n\n散歩した。\n`);
  await writeFile(join(work,'tmp/logs/2026-11-29.md'),'# 2026-11-29\n\n休んだ。\n');
  await writeFile(join(work,'mobile-inbox/2026-11-29.md'),'買い物をした。\n');
  // Each block is independently executable with representative source files.
  await run(process.execPath,[join(work,'dist/index.js'),'--sync-mirrors'],{cwd:work,env});
  await run(join(bin,'python3'),['-m','venv','.venv'],{cwd:work,env});
  const expectedError=block.heading.includes('典型的なエラー') || /--date 2026-13-01|--date\n|--memo\n|--output-dir\n/.test(block.script);
  if(expectedError&&block.script.includes('--mirror-stats'))await writeFile(join(work,'logs/2026-11-27.md'),'changed');
  // Track every command's status; error examples and review-required exits are explicit.
  const selectionScoreFixture=block.script.includes('scripts/candidate-selection.ts run');
  const instrumented=block.script.split('\n').map(line=>!line.trim()||line.trim().startsWith('#')?line:line+'\n__doc_status=$?\nif [ "$__doc_status" -ne 0 ] && [ "$__doc_status" -ne 2 ]'+(selectionScoreFixture?' && [ "$__doc_status" -ne 1 ]':'')+'; then exit "$__doc_status"; fi').join('\n');
  let result;
  try { const r=await run('/bin/bash',['-c',instrumented],{cwd:block.script.includes('git clone ')?root:work,env,timeout:120000,maxBuffer:16*1024*1024});result={id:block.id,line:block.line,exitCode:0,pass:!expectedError&&(!selectionScoreFixture||((r.stdout.match(/"ok": true/g)||[]).length>=16&&!r.stdout.includes('"ok": false'))),transportFixture:selectionScoreFixture}; }
  catch(e){result={id:block.id,line:block.line,exitCode:e.code,pass:expectedError&&e.code===1,error:expectedError?undefined:String(e).slice(0,800),stderr:expectedError?undefined:e.stderr?.slice(-1600)};}
  results.push(result);console.log(`README block ${block.id} line ${block.line}: ${result.pass?'PASS':'FAIL'}`);
 }
 const commands=(await readFile(trace,'utf8')).trim().split('\n').filter(Boolean).map(s=>JSON.parse(s));
 const report={blocks:results,passed:results.filter(r=>r.pass).length,total:blocks.length,setupSubstitutions:commands.filter(c=>/fixture|self-check/.test(c.kind)),note:'All bash blocks executed in temporary workspace. CLI/parser/filesystem real; model transport and network/global installation setup use fixtures. Not live model accuracy or installation validation.'};
 if(process.env.MENTAL_README_REPORT)await writeFile(process.env.MENTAL_README_REPORT,JSON.stringify(report,null,2)+'\n');
 console.log(JSON.stringify({passed:report.passed,total:report.total,setupSubstitutions:report.setupSubstitutions.length}));
 if(report.passed!==report.total)process.exitCode=1;
}finally{await rm(root,{recursive:true,force:true});}

import { spawnSync } from 'node:child_process';
import { mkdirSync, writeFileSync, appendFileSync } from 'node:fs';
import { resolve, join } from 'node:path';
const [tool,...args]=process.argv.slice(2), env=process.env;
const log=(kind)=>appendFileSync(env.MENTAL_README_TRACE,JSON.stringify({tool,args,kind})+'\n');
const run=(bin,argv)=>{const r=spawnSync(bin,argv,{stdio:'inherit',env});if(r.error)throw r.error;process.exit(r.status??1);};
if(tool==='git') {
 if(args[0]==='clone'){if(args.length!==2||args[1]!=='https://github.com/0bmbm005-eng/mental-auto.git')throw new Error('Unexpected clone'); log('fixture-setup');process.exit(0);}
 log('real-temporary-git');run(env.MENTAL_README_GIT,args);
}
if(tool==='npm'){
 if(['install','ci','link'].includes(args[0])){if(args.length!==1)throw new Error('Unexpected npm setup');log('preinstalled-dependency-fixture');process.exit(0);}
 if(args[0]==='run'&&args[1]==='test:readme'){log('self-check-covered-by-parent');process.exit(0);}
 if(args[0]==='run'&&args[1]==='dev'){log('real-preinstalled-tsx');run(env.MENTAL_README_NODE,['--import','tsx','src/index.ts',...args.slice(args[2]==='--'?3:2)]);}
 log('real-npm');run(env.MENTAL_README_NPM,args);
}
if(tool==='npx'){
 if(args[0]!=='tsx')throw new Error('Unexpected npx command');log('real-preinstalled-tsx');run(env.MENTAL_README_NODE,['--import','tsx',...args.slice(1)]);
}
if(tool==='python3'||tool==='python'){
 if(args[0]==='-m'&&args[1]==='venv'&&args.length===3){
  const bin=resolve(args[2],'bin');mkdirSync(bin,{recursive:true});
  const script='#!/bin/sh\nexec "$MENTAL_README_NODE" "$MENTAL_README_SHIM" python "$@"\n';
  writeFileSync(join(bin,'python'),script,{mode:0o755});writeFileSync(join(bin,'python3'),script,{mode:0o755});
  writeFileSync(join(bin,'activate'),`export PATH="${bin}:$PATH"\n`);log('preinstalled-python-fixture');process.exit(0);
 }
 if(args[0]==='-m'&&args[1]==='pip'&&args[2]==='install'){if(args.length!==4||args[3]!=='Janome==0.5.0')throw new Error('Unexpected pip dependency');log('preinstalled-dependency-fixture');process.exit(0);}
 log('real-python');run(env.MENTAL_README_PYTHON,args);
}
if(tool==='ollama'){
 if(args.length===1&&(args[0]==='list'||args[0]==='ps')){log('ollama-status-fixture');process.exit(0);}
 throw new Error('Unexpected ollama command');
}
throw new Error('Unexpected documentation command shim');

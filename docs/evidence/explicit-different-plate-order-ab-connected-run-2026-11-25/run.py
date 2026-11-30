import json, pathlib, shutil, subprocess, importlib.util, hashlib
P=pathlib.Path('/Users/kei/Documents/Codex/2026-11-24/agents-md-git-status-users-kei/outputs/explicit-different-plate-classification-to-modifier-connected-run-2026-11-24')
O=pathlib.Path(__file__).resolve().parent
PYTHON='/Users/kei/Documents/Codex/2026-11-24/agents-md-git-status-users-kei/work/janome-candidate-venv/bin/python'
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def snapshot():
 return {'status':subprocess.check_output(['git','status','--short']).decode(),'diffHash':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'head':subprocess.check_output(['git','rev-parse','HEAD']).decode()}
save(O/'preservation-before.json',snapshot())
shutil.copy('AGENTS.md',O/'AGENTS.reviewed.txt')
# Copy runtime/public prompts only. No private expectations or prior responses.
for case,quote in [('A','今日洗った皿と昨日の台所の皿を片付けた。'),('B','昨日の台所の皿と今日洗った皿を片付けた。')]:
 d=O/case;d.mkdir(exist_ok=False);f=d/'frozen-design';(f/'stage1/public').mkdir(parents=True);(f/'stage2').mkdir()
 for rel in ['connected_runtime.py','occurrence_bridge.unchanged.py','stage1/runtime.py','stage1/public/schema.json','stage1/public/enumerate_candidates.py','stage2/request.template.json']:
  shutil.copy(P/'frozen-design'/rel,f/rel)
 enum=mod('enum_'+case,f/'stage1/public/enumerate_candidates.py');tokens,candidates=enum.enumerate_candidates(quote)
 data={'sourceId':case,'quote':quote,'candidates':candidates};save(f/'stage1/public/input.json',data);save(d/'tokens.json',tokens)
 req=json.loads((P/'stage1.sent.request.json').read_text());req['messages'][1]['content']=json.dumps(data,ensure_ascii=False);save(d/'stage1.sent.request.json',req)
(O/'prepared.txt').write_text('Prepared A/B. No model calls yet. No expected labels used in requests or derivation.\n')

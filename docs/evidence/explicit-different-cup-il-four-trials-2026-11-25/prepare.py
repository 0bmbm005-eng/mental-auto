# -*- coding: utf-8 -*-
import pathlib,json,shutil,hashlib,subprocess,importlib.util,datetime,re
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('explicit-different-cup-ijk-five-trials-2026-11-25')
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def snap():return {'status':subprocess.check_output(['git','status','--short']).decode(),'diffHash':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'head':subprocess.check_output(['git','rev-parse','HEAD']).decode()}
save(O/'preservation-before.json',snap());shutil.copy('AGENTS.md',O/'AGENTS.reviewed.txt');save(O/'previous-evidence-hashes.json',{str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in P.rglob('*') if f.is_file()})
quotes={'I':'今日洗っておいたコップを片付けた。そのあと、昨日台所にあったコップも片付けた。','L':'今日洗っておいたコップを片付けた。昨日台所にあったコップも片付けた。'}
for trial in ['I1','I2','L1','L2']:
 case=trial[0];quote=quotes[case];d=O/trial;d.mkdir();shutil.copytree(P/'I/frozen-design',d/'frozen-design',ignore=shutil.ignore_patterns('__pycache__'))
 f=d/'frozen-design/stage1/public/enumerate_candidates.py';s=importlib.util.spec_from_file_location('enum_'+trial,f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);tokens,candidates=m.enumerate_candidates(quote)
 data={'sourceId':case,'quote':quote,'candidates':candidates};save(d/'frozen-design/stage1/public/input.json',data);save(d/'tokens.json',tokens)
 req=json.loads((P/'I/stage1.sent.request.json').read_text());req['messages'][1]['content']=json.dumps(data,ensure_ascii=False);save(d/'stage1.sent.request.json',req)
 mods=['今日洗っておいた','昨日台所にあった'] if case!='K' else ['昨日台所にあった','今日洗っておいた'];occ=[]
 for match,mod in zip(re.finditer('コップ',quote),mods):
  start=match.start()-len(mod);assert quote[start:match.start()]==mod
  occ.append({'nounSpan':[match.start(),match.end()],'modifierQuotes':[mod],'modifierSpans':[[start,match.start()]]})
 labels={c['id']:('物体' if c['surface']=='コップ' else '時間' if c['surface'] in ['今日','昨日','あと'] else '場所' if c['surface']=='台所' else '抽象・判断表現' if c['surface']=='の' else 'その他') for c in candidates}
 save(d/'expected.PRIVATE.json',{'quote':quote,'occurrences':occ,'classification':labels,'derivedObjectSpans':[x['nounSpan'] for x in occ],'connection':'全category物体のID・位置を今回の応答から転送','frozenAt':datetime.datetime.now(datetime.timezone.utc).isoformat()})
 print(trial,occ,[(c['surface'],c['id'],labels[c['id']]) for c in candidates])
save(O/'frozen-expectation-hashes.json',{t:hashlib.sha256((O/t/'expected.PRIVATE.json').read_bytes()).hexdigest() for t in ['I1','I2','L1','L2']})
s=(P/'execute.py').read_text().replace("['I','J1','J2','K1','K2']","['I1','I2','L1','L2']");(O/'execute.py').write_text(s)

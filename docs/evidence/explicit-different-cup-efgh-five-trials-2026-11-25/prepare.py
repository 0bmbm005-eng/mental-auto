import pathlib,json,shutil,hashlib,subprocess,importlib.util,datetime
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('explicit-different-cup-clause-e-connected-run-2026-11-25')
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def snap():return {'status':subprocess.check_output(['git','status','--short']).decode(),'diffHash':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'head':subprocess.check_output(['git','rev-parse','HEAD']).decode()}
save(O/'preservation-before.json',snap());shutil.copy('AGENTS.md',O/'AGENTS.reviewed.txt');save(O/'previous-evidence-hashes.json',{str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in P.rglob('*') if f.is_file()})
clauses={'E':['今日洗っておいた','昨日台所にあった'],'F1':['昨日台所にあった','今日洗っておいた'],'F2':['昨日台所にあった','今日洗っておいた'],'G':['今日洗っておいた','昨日台所にあった','今朝使った'],'H':['今日洗っておいた','']}
for trial,mods in clauses.items():
 case=trial[0];quote='と'.join(m+'コップ' for m in mods)+'を片付けた。';d=O/trial;d.mkdir();shutil.copytree(P/'E/frozen-design',d/'frozen-design',ignore=shutil.ignore_patterns('__pycache__'))
 f=d/'frozen-design/stage1/public/enumerate_candidates.py';s=importlib.util.spec_from_file_location('enum_'+trial,f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);tokens,candidates=m.enumerate_candidates(quote)
 data={'sourceId':case,'quote':quote,'candidates':candidates};save(d/'frozen-design/stage1/public/input.json',data);save(d/'tokens.json',tokens)
 req=json.loads((P/'E/stage1.sent.request.json').read_text());req['messages'][1]['content']=json.dumps(data,ensure_ascii=False);save(d/'stage1.sent.request.json',req)
 expected=[];offset=0
 for mod in mods:
  a=offset+len(mod);expected.append({'nounSpan':[a,a+len('コップ')],'modifierQuotes':[mod] if mod else [],'modifierSpans':[[offset,a]] if mod else []});offset=a+len('コップ')+len('と')
 assert all(quote[x['nounSpan'][0]:x['nounSpan'][1]]=='コップ' for x in expected)
 save(d/'expected.PRIVATE.json',{'quote':quote,'occurrences':expected,'classification':{c['id']:('物体' if c['surface']=='コップ' else '時間' if c['surface'] in ['今日','昨日','今朝'] else '場所' if c['surface']=='台所' else 'その他') for c in candidates},'frozenAt':datetime.datetime.now(datetime.timezone.utc).isoformat()})
 print(trial,quote,expected)
save(O/'frozen-expectation-hashes.json',{t:hashlib.sha256((O/t/'expected.PRIVATE.json').read_bytes()).hexdigest() for t in clauses})
for stage in ['stage1','stage2']:
 req=json.loads((P/'E'/(stage+'.sent.request.json')).read_text());print(stage,'reviewed settings/schema/system',req['model'],req['options'],hashlib.sha256(req['messages'][0]['content'].encode()).hexdigest());save(O/(stage+'.reviewed-baseline-request.json'),req)

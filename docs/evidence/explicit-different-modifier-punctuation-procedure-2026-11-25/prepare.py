# -*- coding: utf-8 -*-
import pathlib,json,hashlib,subprocess,shutil,copy,importlib.util,difflib,datetime
O=pathlib.Path(__file__).resolve().parent;B=O.parent
IL=B/'explicit-different-cup-il-four-trials-2026-11-25';ONE=B/'explicit-different-cup-ilm-one-sentence-diagnostic-2026-11-25';EFGH=B/'explicit-different-cup-efgh-five-trials-2026-11-25'
ADD='対象ごとに、対象名詞を直接限定する節と、文の主動作を特定してください。時間や順序を表す語句は、それが直接かかる動詞が限定節の中にある場合に限り、修飾引用に含めてください。引用は原文の連続範囲とし、応答は既存Schemaに従ってください。'
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def read(p):return json.loads(p.read_text())
snap={'status':subprocess.check_output(['git','status','--short']).decode(),'diffHash':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'stagedDiffHash':hashlib.sha256(subprocess.check_output(['git','diff','--cached'])).hexdigest(),'head':subprocess.check_output(['git','rev-parse','HEAD']).decode()};save(O/'preservation-before.json',snap);shutil.copy('AGENTS.md',O/'AGENTS.reviewed.txt')
save(O/'previous-evidence-hashes.json',{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in B.rglob('*') if f.is_file() and O not in f.parents})
current=read(IL/'I1/stage2.sent.request.json');system=current['messages'][0]['content'];revised=system.replace('\n\nコードフェンス','\n'+ADD+'\n\nコードフェンス',1);assert revised.replace('\n'+ADD,'',1)==system
(O/'instructions.current.txt').write_text(system);(O/'instructions.experimental.txt').write_text(revised);(O/'instructions.diff.txt').write_text(''.join(difflib.unified_diff(system.splitlines(True),revised.splitlines(True),fromfile='current-original-free-extraction',tofile='experimental-procedure')));save(O/'added-instruction.json',{'text':ADD,'base':'original free extraction; no one-sentence addition, contrast examples, or candidates'})
sources={'I':IL/'I1/stage2.sent.request.json','L':IL/'L1/stage2.sent.request.json','M':ONE/'M/current/stage2.sent.request.json','E':EFGH/'E/stage2.sent.request.json','G':EFGH/'G/stage2.sent.request.json','H':EFGH/'H/stage2.sent.request.json'}
# Gold is a separate pre-send artifact and never part of requests/runtime.
for case,p in sources.items():
 d=O/'cases'/case;d.mkdir(parents=True);req=read(p);assert req['messages'][0]['content']==system;assert all(req[k]==current[k] for k in ['model','think','stream','options','format']);save(d/'stage2.current.template.json',req);save(d/'source-provenance.json',{'type':'saved-stage2-input','request':str(p.resolve()),'userContentSha256':hashlib.sha256(req['messages'][1]['content'].encode()).hexdigest()})
 goldpath=IL/('I1' if case=='I' else 'L1')/'expected.PRIVATE.json' if case in ['I','L'] else ONE/'M/expected.PRIVATE.json' if case=='M' else EFGH/case/'expected.PRIVATE.json';g=read(goldpath);save(d/'expected.PRIVATE.json',{'mode':'scored','quote':json.loads(req['messages'][1]['content'])['quote'],'occurrences':g['occurrences'],'frozenAt':datetime.datetime.now(datetime.timezone.utc).isoformat()})
new={'I_prime':'今日洗っておいたコップを片付けた。そのあと昨日台所にあったコップも片付けた。','M_prime':'そのあと、使ったコップを片付けた。','N':'本を戻した。その後で、棚にあった箱を運んだ。','O':'昨日、台所にあったコップを片付けた。'}
for case,quote in new.items():
 d=O/'cases'/case;d.mkdir(parents=True);shutil.copytree(IL/'I1/frozen-design',d/'frozen-design',ignore=shutil.ignore_patterns('__pycache__'));f=d/'frozen-design/stage1/public/enumerate_candidates.py';s=importlib.util.spec_from_file_location('enum_'+case,f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);tokens,candidates=m.enumerate_candidates(quote);data={'sourceId':case,'quote':quote,'candidates':candidates};save(d/'frozen-design/stage1/public/input.json',data);save(d/'tokens.json',tokens);r=read(IL/'I1/stage1.sent.request.json');r['messages'][1]['content']=json.dumps(data,ensure_ascii=False);save(d/'stage1.sent.request.json',r)
 occurrences=[]
 for c in candidates:
  if c['surface'] not in ['コップ','本','箱']:continue
  modifier=None if case in ['I_prime','M_prime'] else '' if c['surface']=='本' else '棚にあった' if case=='N' else '昨日、台所にあった'
  if modifier is not None:
   start=c['start']-len(modifier);assert quote[start:c['start']]==modifier
  occurrences.append({'nounSpan':[c['start'],c['end']],'coreQuote':c['surface'],'modifierQuotes':None if modifier is None else [modifier] if modifier else [],'modifierSpans':None if modifier is None else [[start,c['start']]] if modifier else []})
 gold={'mode':'observation-only' if case in ['I_prime','M_prime'] else 'scored','quote':quote,'occurrences':occurrences,'classification':{c['id']:('物体' if c['surface'] in ['コップ','本','箱'] else '場所' if c['surface'] in ['台所','棚'] else '時間' if c['surface'] in ['昨日','あと','後','その後'] else 'その他') for c in candidates},'frozenAt':datetime.datetime.now(datetime.timezone.utc).isoformat()};save(d/'expected.PRIVATE.json',gold);save(d/'source-provenance.json',{'type':'fresh-stage1-derived','quote':quote})
 print(case,[(c['id'],c['surface'],c['start'],c['end']) for c in candidates],occurrences)
plan=[]
for c in ['I','I_prime','M','M_prime']:
 for n in [1,2]:plan.append({'trial':c+'-current-'+str(n),'case':c,'variant':'current','section':'punctuation'})
for c in ['L','N','O']:plan.append({'trial':c+'-current-1','case':c,'variant':'current','section':'baseline'})
for c in ['I','L','M','N','O']:
 for n in [1,2]:plan.append({'trial':c+'-experimental-'+str(n),'case':c,'variant':'experimental','section':'procedure'})
for c in ['E','G','H']:plan.append({'trial':c+'-experimental-regression','case':c,'variant':'experimental','section':'conditional-regression'})
save(O/'plan.json',{'stage1Cases':list(new),'stage2Trials':plan,'stage1Count':4,'unconditionalStage2Count':21,'conditionalStage2Count':3,'maximumPlannedModelCalls':28,'userMaximum':29,'retryCount':0,'timeouts':{'connect':5,'perCall':180},'eligibility':'I/L/M/N/O experimental all 2/2 exact quote coverage + object ID/position retention. I/L first modifier too. N book has no modifier.'});save(O/'frozen-expectation-hashes.json',{d.name:hashlib.sha256((d/'expected.PRIVATE.json').read_bytes()).hexdigest() for d in (O/'cases').iterdir()});print('Expectations frozen, model calls planned <=28')

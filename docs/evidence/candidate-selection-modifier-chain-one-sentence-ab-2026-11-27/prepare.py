# coding: utf-8
from pathlib import Path
import json,hashlib
root=Path('/Users/kei/projects/mental-auto/docs/evidence');base=root/'candidate-selection-canonical-span-order-ab-2026-11-27';stress=root/'candidate-selection-canonical-unseen-eight-2026-11-27';out=root/'candidate-selection-modifier-chain-one-sentence-ab-2026-11-27';out.mkdir(exist_ok=False)
read=lambda p:json.loads(p.read_text());old=read(base/'requests.json');gold=read(base/'expected.PRIVATE.json');pre=read(base/'preflight.json');t=read(stress/'requests.json');tg=read(stress/'expected.PRIVATE.json');req={};expected={};groups={};original={}
sentence='対象名詞に直接かかる修飾節では、その節に含まれる名詞や動詞にかかる時間表現・修飾も含めて全体を選び、対象名詞とは別の名詞出現の修飾は選ばないでください。'
def add(r):
 q=json.loads(json.dumps(r));s=q['messages'][0]['content'];assert s.count('候補順に意味はありません。')==1;q['messages'][0]['content']=s.replace('候補順に意味はありません。',sentence+'候補順に意味はありません。');return q
cases=[(t[k],tg[k]) for k in ['T1-canonical','T2-canonical','T8-canonical']]+[(old[k],gold[k]) for k in ['gate-7-canonical','gate-8-canonical','gate-3-canonical','gate-1-canonical','gate-5-canonical']]
for i,(r,g) in enumerate(cases,1):
 for mode in ['control','chain']:
  n='gate-'+str(i)+'-'+mode;req[n]=r if mode=='control' else add(r);expected[n]=g;groups[n]='gate-'+mode;original[n]=r
for key,r in old.items():
 if pre['groups'][key] in ['regression','orders','holdout-canonical']:
  n=key+'-chain';req[n]=add(r);expected[n]=gold[key];groups[n]='validation';original[n]=r
for key,r in t.items():
 if key.endswith('-canonical'):
  n=key+'-chain';req[n]=add(r);expected[n]=tg[key];groups[n]='validation';original[n]=r
assert len(req)==78
for n,r in req.items():
 c=json.loads(json.dumps(r));c['messages'][0]['content']=c['messages'][0]['content'].replace(sentence,'');assert c==original[n];u=json.loads(r['messages'][1]['content']);g=expected[n];a,b=g['expectedSpan'];assert u['quote'][a:b]==g['expectedQuote']
for f,v in [('requests.json',req),('original-requests.json',original),('expected.PRIVATE.json',expected),('preflight.json',dict(groups=groups,maxRequests=78,gateRequests=16,conditionalValidation=62,onlyOneSentenceAdded=True,modelSettingsSchemaCandidatesFixed=True,codepointsVerified=True,noRetries=True))]:(out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'DESIGN.txt').write_text('候補順統一+位置除外+API enum済み保存リクエストに1文だけ追加。\n'+sentence+'\nT1/T2/T8/M/I/F4/H1/N1各版各1回、計16。比較8/8時のみ事前固定62条件を各1回。既知30+元候補順20（統一後4種）+O4件+T8件。結果後差替え/追加案/再試行なし。正解採点専用。本体取り込みなし。\n')
bench=(base/'benchmark.mjs').read_text();a=bench.index(" const group=read('preflight.json')");b=bench.index(' const caseId=',a);bench=bench[:a]+" const group=read('preflight.json').groups[variant];\n if(group==='validation' && rows.filter(r=>read('preflight.json').groups[r.variant]==='gate-chain').some(r=>!r.pass)){save('gate.json',{passed:false});break;}\n"+bench[b:];(out/'benchmark.mjs').write_text(bench);(out/'run-temporary.py').write_text((base/'run-temporary.py').read_text());(out/'prepare.py').write_text(Path(__file__).read_text())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','original-requests.json','expected.PRIVATE.json','preflight.json','DESIGN.txt']},indent=2)+'\n');print(out)

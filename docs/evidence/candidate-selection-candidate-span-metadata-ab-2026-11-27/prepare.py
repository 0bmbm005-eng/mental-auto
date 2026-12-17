# coding: utf-8
from pathlib import Path
import json,hashlib
root=Path('/Users/kei/projects/mental-auto/docs/evidence');base=root/'candidate-selection-modifier-chain-one-sentence-ab-2026-11-27';out=root/'candidate-selection-candidate-span-metadata-ab-2026-11-27';out.mkdir(exist_ok=False)
read=lambda f:json.loads((base/f).read_text());old=read('requests.json');gold=read('expected.PRIVATE.json');pre=read('preflight.json');req={};expected={};groups={};original={}
def metadata(r):
 q=json.loads(json.dumps(r));u=json.loads(q['messages'][1]['content']);assert 'candidateSpans' not in u
 spans=[]
 for c in u['candidateQuotes']:
  assert u['quote'].count(c)==1;s=u['quote'].index(c);e=s+len(c);assert u['quote'][s:e]==c;spans.append(dict(quote=c,start=s,end=e))
 u['candidateSpans']=spans;q['messages'][1]['content']=json.dumps(u,ensure_ascii=False);return q
for i in range(1,9):
 key='gate-'+str(i)+'-chain';r=old[key]
 for mode in ['control','metadata']:
  n='gate-'+str(i)+'-'+mode;req[n]=r if mode=='control' else metadata(r);expected[n]=gold[key];groups[n]='gate-'+mode;original[n]=r
for key,r in old.items():
 if pre['groups'][key]=='validation':
  n=key+'-metadata';req[n]=metadata(r);expected[n]=gold[key];groups[n]='validation';original[n]=r
assert len(req)==78
for n,q in req.items():
 u=json.loads(q['messages'][1]['content']);o=json.loads(original[n]['messages'][1]['content']);u.pop('candidateSpans',None);assert u==o
 c=json.loads(json.dumps(q));c['messages'][1]['content']=original[n]['messages'][1]['content'];assert c==original[n]
 g=expected[n];a,b=g['expectedSpan'];assert o['quote'][a:b]==g['expectedQuote']
for f,v in [('requests.json',req),('original-requests.json',original),('expected.PRIVATE.json',expected),('preflight.json',dict(groups=groups,maxRequests=78,gateRequests=16,conditionalValidation=62,onlyCandidateSpansFieldAdded=True,spansUseNoGold=True,settingsSchemaInstructionsFixed=True,codepointsVerified=True,noRetries=True))]:(out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'DESIGN.txt').write_text('対照は直前の修飾連鎖1文追加版。比較版はuser入力にcandidateSpans配列だけ追加。全候補のquote/start/endを原文の一意出現からコードポイント単位で機械算出。期待値・文意・対象への正誤ラベルを使わない。既存の指示・候補と順序・原文・モデル・設定・Schema固定。\nT1/T2/T8/M/I/F4/H1/N1各版1回16件。metadata8/8時のみ事前固定62条件を各1回。最大78件。結果後差替え・追加試行なし。全件合格でも本体取り込みなし。\n')
bench=(base/'benchmark.mjs').read_text().replace("==='gate-chain'","==='gate-metadata'");(out/'benchmark.mjs').write_text(bench);(out/'run-temporary.py').write_text((base/'run-temporary.py').read_text());(out/'prepare.py').write_text(Path(__file__).read_text())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','original-requests.json','expected.PRIVATE.json','preflight.json','DESIGN.txt']},indent=2)+'\n');print(out)

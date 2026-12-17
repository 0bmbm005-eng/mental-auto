# coding: utf-8
from pathlib import Path
import json,hashlib
root=Path('/Users/kei/projects/mental-auto/docs/evidence');base=root/'candidate-selection-enum-schema-regression-holdout-2026-11-27';out=root/'candidate-selection-enum-format-only-ab-2026-11-27';out.mkdir(exist_ok=False)
read=lambda p:json.loads(p.read_text());old=read(base/'requests.json');gold=read(base/'expected.PRIVATE.json');pre=read(base/'preflight.json');saved=read(root/'candidate-selection-span-filter-regression-holdout-2026-11-27/requests.json');system=next(iter(saved.values()))['messages'][0]['content'];marker=chr(10)+'出力JSON Schema:'+chr(10)
req={};expected={};groups={}
def formatonly(r):
 q=json.loads(json.dumps(r));s=q['messages'][0]['content'];assert s.split(marker)[0]==system.split(marker)[0];schema=json.loads(system.split(marker)[1]);enumless=json.loads(json.dumps(r['format']));enumless['properties']['selectedQuote'].pop('enum');assert schema==enumless;q['messages'][0]['content']=system
 check=json.loads(json.dumps(q));check['messages'][0]['content']=r['messages'][0]['content'];assert check==r;return q
keys=['H1-known-regression-filtered-enum','J1-retention-regression-filtered-enum','F4-fixed-composite-regression-filtered-enum','N1-order3-filtered-enum','N1-order5-filtered-enum','E4-fixed-boundary-regression-filtered-enum','M-fixed-legacy-regression-filtered-enum','I-fixed-legacy-regression-filtered-enum']
for i,key in enumerate(keys,1):
 for mode in ['control','formatonly']:
  name='gate-'+str(i)+'-'+mode;req[name]=old[key] if mode=='control' else formatonly(old[key]);expected[name]=gold[key];groups[name]='gate-'+mode
for key,r in old.items():
 if pre['groups'][key] in ['regression','orders']:
  name=key+'-formatonly';req[name]=formatonly(r);expected[name]=gold[key];groups[name]=pre['groups'][key]
for cid in ['O1','O2','O3','O4']:
 key=cid+'-enum'
 for mode in ['control','formatonly']:
  name=cid+'-'+mode;req[name]=old[key] if mode=='control' else formatonly(old[key]);expected[name]=gold[key];groups[name]='holdout-'+mode
for name,r in req.items():
 u=json.loads(r['messages'][1]['content']);g=expected[name];a,b=g['expectedSpan'];assert u['quote'][a:b]==g['expectedQuote'];assert r['format']['properties']['selectedQuote']['enum']==u['candidateQuotes']
assert len(req)==74
for f,v in [('requests.json',req),('expected.PRIVATE.json',expected),('preflight.json',dict(groups=groups,maxRequests=74,gateRequests=16,conditionalRegression=30,conditionalOrders=20,conditionalHoldout=8,onlyEmbeddedSchemaChanged=True,formatEnumUnchanged=True,restoredExactSavedSystem=True,codepointsVerified=True,noRetries=True))]:(out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'DESIGN.txt').write_text('対照=API formatとsystem埋込Schemaの両方に全候補enum。比較=API format enumを同一に維持しsystemのみ元の保存内容へ戻す。選択基準・原文・候補と順序・モデル・設定・API Schemaは同一。指示内Schemaは列挙のない上位制約で、API Schemaと矛盾しない。期待値はenumに不使用。\nH1/J1/F4/N1失敗2順/E4/M/Iの8条件各版1回16件。比較8/8時のみ保存済み30回帰+20順。全50件合格時のみ前回未実行の固定O1-O4各版1回8件。最大74件。結果後の差替え・追加試行なし。本体取り込みなし。\n')
bench=(base/'benchmark.mjs').read_text().replace("==='gate-enum'","==='gate-formatonly'")
(out/'benchmark.mjs').write_text(bench);(out/'run-temporary.py').write_text((base/'run-temporary.py').read_text());(out/'prepare.py').write_text(Path(__file__).read_text())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','preflight.json','DESIGN.txt']},indent=2)+'\n')
print(out)

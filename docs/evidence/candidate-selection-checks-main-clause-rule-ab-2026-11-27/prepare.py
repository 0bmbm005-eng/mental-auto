# coding: utf-8
from pathlib import Path
import json,hashlib
root=Path('/Users/kei/projects/mental-auto/docs/evidence');base=root/'candidate-selection-explicit-candidate-checks-ab-2026-11-27';out=root/'candidate-selection-checks-main-clause-rule-ab-2026-11-27';out.mkdir(exist_ok=False)
read=lambda f:json.loads((base/f).read_text());old=read('requests.json');gold=read('expected.PRIVATE.json');pre=read('preflight.json');req={};expected={};groups={};original={}
sentence='主節の動作の時点や文全体の接続を示す語句を含む候補はincludesMainClause=trueとして除外し、その語句だけを除いたことを理由にomitsModifier=trueにしないでください。'
def add(r):
 q=json.loads(json.dumps(r));s=q['messages'][0]['content'];assert s.count('候補順に意味はありません。')==1;q['messages'][0]['content']=s.replace('候補順に意味はありません。',sentence+'候補順に意味はありません。');return q
for i in range(1,9):
 key='gate-'+str(i)+'-checks';r=old[key]
 for mode in ['control','binding']:
  n='gate-'+str(i)+'-'+mode;req[n]=r if mode=='control' else add(r);expected[n]=gold[key];groups[n]='gate-'+mode;original[n]=r
for key,r in old.items():
 if pre['groups'][key]=='validation':
  n=key+'-binding';req[n]=add(r);expected[n]=gold[key];groups[n]='validation';original[n]=r
assert len(req)==78
for n,r in req.items():
 q=json.loads(json.dumps(r));q['messages'][0]['content']=q['messages'][0]['content'].replace(sentence,'');assert q==original[n]
 u=json.loads(r['messages'][1]['content']);g=expected[n];a,b=g['expectedSpan'];assert u['quote'][a:b]==g['expectedQuote']
for f,v in [('requests.json',req),('original-requests.json',original),('expected.PRIVATE.json',expected),('preflight.json',dict(groups=groups,maxRequests=78,gateRequests=16,conditionalValidation=62,onlyOneSentenceAdded=True,settingsSchemaCandidatesFixed=True,codepointsVerified=True,noRetries=True))]:(out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'DESIGN.txt').write_text('候補別明示判定の保存リクエストに次の1文だけ追加。\n'+sentence+'\n入力・候補順・モデル・設定・候補別判定Schemaを固定。正解は採点専用。T1/T2/T8/M/I/F4/H1/N1各版各1回、計16。比較8/8時のみ事前固定62条件を追加。全最大78件。結果後差替え・追加試行なし。候補別判定を使った後処理や回答修正なし。不正配列/打切りは不合格。本体取り込みなし。\n')
bench=(base/'benchmark.mjs').read_text().replace("==='gate-checks'","==='gate-binding'");(out/'benchmark.mjs').write_text(bench);(out/'run-temporary.py').write_text((base/'run-temporary.py').read_text());(out/'prepare.py').write_text(Path(__file__).read_text())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','original-requests.json','expected.PRIVATE.json','preflight.json','DESIGN.txt','benchmark.mjs']},indent=2)+'\n');print(out)

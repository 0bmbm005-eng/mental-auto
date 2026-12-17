# coding: utf-8
from pathlib import Path
import json,hashlib
root=Path('/Users/kei/projects/mental-auto/docs/evidence');base=root/'candidate-selection-enum-format-only-ab-2026-11-27';out=root/'candidate-selection-canonical-span-order-ab-2026-11-27';out.mkdir(exist_ok=False)
read=lambda p:json.loads(p.read_text());old=read(base/'requests.json');gold=read(base/'expected.PRIVATE.json');pre=read(base/'preflight.json');req={};expected={};groups={};original={}
def canonical(r):
 q=json.loads(json.dumps(r));u=json.loads(q['messages'][1]['content']);text=u['quote']
 for c in u['candidateQuotes']:assert text.count(c)==1
 u['candidateQuotes']=sorted(u['candidateQuotes'],key=lambda c:(text.index(c),text.index(c)+len(c)))
 q['messages'][1]['content']=json.dumps(u,ensure_ascii=False);q['format']['properties']['selectedQuote']['enum']=list(u['candidateQuotes']);return q
for i in range(1,9):
 key='gate-'+str(i)+'-formatonly'
 for mode in ['control','canonical']:
  name='gate-'+str(i)+'-'+mode;req[name]=old[key] if mode=='control' else canonical(old[key]);expected[name]=dict(gold[key]);groups[name]='gate-'+mode;original[name]=old[key]
for key,r in old.items():
 if pre['groups'][key] in ['regression','orders']:
  name=key+'-canonical';req[name]=canonical(r);expected[name]=dict(gold[key]);groups[name]=pre['groups'][key];original[name]=r
for cid in ['O1','O2','O3','O4']:
 key=cid+'-formatonly'
 for mode in ['control','canonical']:
  name=cid+'-'+mode;req[name]=old[key] if mode=='control' else canonical(old[key]);expected[name]=dict(gold[key]);groups[name]='holdout-'+mode;original[name]=old[key]
for name,r in req.items():
 u=json.loads(r['messages'][1]['content']);g=expected[name];g['originalRank']=g['expectedRank'];g['expectedRank']=u['candidateQuotes'].index(g['expectedQuote'])+1;a,b=g['expectedSpan'];assert u['quote'][a:b]==g['expectedQuote']
 o=original[name];assert r['messages'][0]==o['messages'][0]
 for f in ['model','options','think','stream']:assert r[f]==o[f]
assert len(req)==74
for f,v in [('requests.json',req),('original-requests.json',original),('expected.PRIVATE.json',expected),('preflight.json',dict(groups=groups,maxRequests=74,gateRequests=16,conditionalRegression=30,conditionalOrders=20,conditionalHoldout=8,rule='ascending unique source codepoint start; ties ascending end',onlyCandidateAndEnumOrderChanged=True,noGoldUsedToSort=True,codepointsVerified=True,noRetries=True))]:(out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'DESIGN.txt').write_text('位置除外+APIのみenum方式を対照。比較は候補を原文コードポイント開始位置昇順、同位置なら終了位置昇順に機械的統一し、API enumも同順に同期。文意・正解・候補の優劣でソートしない。入力候補の集合・指示・モデル・生成設定・Schemaの制約内容は固定。候補順を変更する別方式。\n8条件各版1回16件。比較8/8時だけ30回帰+20入力順。全50件合格時だけ未実行の固定O1-O4各版1回8件。最大74件。入力順を変えても統一後は同一入力になるため独立候補順数とは数えない。結果後変更・追加試行なし。本体取り込みなし。\n')
bench=(base/'benchmark.mjs').read_text().replace("==='gate-formatonly'","==='gate-canonical'");(out/'benchmark.mjs').write_text(bench);(out/'run-temporary.py').write_text((base/'run-temporary.py').read_text());(out/'prepare.py').write_text(Path(__file__).read_text())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','original-requests.json','expected.PRIVATE.json','preflight.json','DESIGN.txt']},indent=2)+'\n');print(out)

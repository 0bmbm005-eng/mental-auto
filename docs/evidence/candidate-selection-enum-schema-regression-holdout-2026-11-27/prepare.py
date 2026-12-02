# coding: utf-8
from pathlib import Path
import json,hashlib
root=Path('/Users/kei/projects/mental-auto/docs/evidence');base=root/'candidate-selection-span-filter-new-four-all-orders-2026-11-27';prior=root/'candidate-selection-span-filter-regression-holdout-2026-11-27';out=root/'candidate-selection-enum-schema-regression-holdout-2026-11-27';out.mkdir(exist_ok=True)
read=lambda p:json.loads(p.read_text());old=read(base/'requests.json');gold=read(base/'expected.PRIVATE.json');reg=read(prior/'requests.json');reggold=read(prior/'expected.PRIVATE.json');regpre=read(prior/'preflight.json');req={};expected={};groups={}
def constrained(r):
 q=json.loads(json.dumps(r));u=json.loads(q['messages'][1]['content']);q['format']['properties']['selectedQuote']['enum']=list(u['candidateQuotes'])
 s=q['messages'][0]['content'];marker=chr(10)+'出力JSON Schema:'+chr(10);assert s.count(marker)==1;prefix,oldSchema=s.split(marker);assert json.loads(oldSchema)==r['format'];q['messages'][0]['content']=prefix+marker+json.dumps(q['format'],ensure_ascii=False,indent=2)
 check=json.loads(json.dumps(q));check['format']['properties']['selectedQuote'].pop('enum');check['messages'][0]['content']=r['messages'][0]['content'];assert check==r
 return q
for i in range(1,7):
 key='N1-order'+str(i)+'-filtered'
 for mode in ['control','enum']:
  name='gate-'+str(i)+'-'+mode;req[name]=old[key] if mode=='control' else constrained(old[key]);expected[name]=gold[key];groups[name]='gate-'+mode
for key,r in reg.items():
 if regpre['groups'][key]=='regression':
  name=key+'-enum';req[name]=constrained(r);expected[name]=reggold[key];groups[name]='regression'
for key,r in old.items():
 if key.endswith('-filtered'):
  name=key+'-enum';req[name]=constrained(r);expected[name]=gold[key];groups[name]='orders'
items=[('O1','昨夜、翌朝使う予定だった鍋を洗った。','鍋',['使う予定だった','昨夜、翌朝使う予定だった','翌朝使う予定だった鍋','翌朝使う予定だった'],'翌朝使う予定だった'),('O2','先週借りた古い辞書を今朝返した。','辞書',['古い','借りた古い','先週借りた古い辞書','先週借りた古い'],'先週借りた古い'),('O3','私は、先に見つけた箱ではなく、そのあと運んだ箱を昨日開けた。','箱',['運んだ','そのあと運んだ箱','そのあと運んだ'],'そのあと運んだ'),('O4','😀それから、昨日届いた小包を開けた。','小包',['それから、昨日届いた','昨日届いた小包','昨日届いた','届いた'],'昨日届いた')]
for cid,text,noun,cands,answer in items:
 # Same target-span exclusion as previous method, independent of gold.
 pos=text.rindex(noun);filtered=[]
 for c in cands:
  assert text.count(c)==1;s=text.index(c);e=s+len(c)
  if not(s<pos+len(noun) and e>pos):filtered.append(c)
 r=json.loads(json.dumps(next(iter(old.values()))));u=json.loads(r['messages'][1]['content']);u.update(sourceId=cid,quote=text,nounMentions=[dict(mentionId=cid.lower()+'001',coreQuote=noun,start=pos,end=pos+len(noun))],selectionTargetId=cid.lower()+'001',candidateQuotes=filtered);r['messages'][1]['content']=json.dumps(u,ensure_ascii=False);start=text.index(answer);g=dict(expectedQuote=answer,expectedSpan=[start,start+len(answer)],expectedRank=filtered.index(answer)+1)
 for mode in ['control','enum']:
  name=cid+'-'+mode;req[name]=r if mode=='control' else constrained(r);expected[name]=g;groups[name]='holdout-'+mode
for name,r in req.items():
 u=json.loads(r['messages'][1]['content']);g=expected[name];a,b=g['expectedSpan'];assert u['quote'][a:b]==g['expectedQuote'];assert u['candidateQuotes'][g['expectedRank']-1]==g['expectedQuote']
assert len(req)==70
for f,v in [('requests.json',req),('expected.PRIVATE.json',expected),('preflight.json',dict(groups=groups,maxRequests=70,gateRequests=12,conditionalRegression=30,conditionalOrders=20,conditionalHoldout=8,onlyEnumAndMirroredSchemaChanged=True,enumAllCandidatesInInputOrder=True,modelSettingsAndSelectionCriteriaFixed=True,codepointsVerified=True,noRetries=True))]:(out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'DESIGN.txt').write_text('位置情報候補除外済みリクエストのselectedQuote Schemaに、送信候補すべてを同順でenumとして列挙。formatとsystemに埋込済みSchemaを同期。選択基準・原文・候補順・モデル・生成設定は固定。期待値はenum構築に不使用。\nN1全6順の各版1回、計12。enum6/6時のみ既存30回帰とN1-N4全20順を追加。全50件合格なら事前固定O1-O4各版1回8件。最大70。候補外出力防止と意味上の正解選択を分けて採点。結果後差替え・追加試行なし。本体取り込みなし。\n')
bench=(base/'benchmark.mjs').read_text();needle=" const caseId=variant.split('-')[0]";gate=" const group=read('preflight.json').groups[variant];\n if(!group.startsWith('gate-') && rows.filter(r=>read('preflight.json').groups[r.variant]==='gate-enum').some(r=>!r.pass)){save('gate.json',{passed:false});break;}\n if(group.startsWith('holdout-') && rows.filter(r=>['regression','orders'].includes(read('preflight.json').groups[r.variant])).some(r=>!r.pass)){save('holdout-gate.json',{passed:false});break;}\n";assert needle in bench;bench=bench.replace(needle,gate+needle)
(out/'benchmark.mjs').write_text(bench);(out/'run-temporary.py').write_text((base/'run-temporary.py').read_text());(out/'prepare.py').write_text(Path(__file__).read_text())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','preflight.json','DESIGN.txt']},indent=2)+'\n')
print(out)

# coding: utf-8
from pathlib import Path
import json,hashlib
root=Path('/Users/kei/projects/mental-auto/docs/evidence');base=root/'candidate-selection-enum-format-only-ab-2026-11-27';out=root/'candidate-selection-index-output-ab-2026-11-27';out.mkdir(exist_ok=False)
read=lambda p:json.loads(p.read_text());old=read(base/'requests.json');gold=read(base/'expected.PRIVATE.json');pre=read(base/'preflight.json');req={};expected={};groups={}
marker=chr(10)+'出力JSON Schema:'+chr(10)
def index_request(r):
 q=json.loads(json.dumps(r));u=json.loads(q['messages'][1]['content']);schema=json.loads(json.dumps(q['format']));schema['properties'].pop('selectedQuote');schema['properties']['candidateIndex']={'type':'integer','enum':list(range(1,len(u['candidateQuotes'])+1))};schema['required']=['mentionId','candidateIndex'];q['format']=schema
 s=q['messages'][0]['content'].split(marker)[0];a='対象のmentionIdと候補文字列をそのままselectedQuoteとしてSchemaに従うJSONで返してください。';b='対象のmentionIdと、candidateQuotesの先頭を1とする候補番号をcandidateIndexとしてSchemaに従うJSONで返してください。';assert s.count(a)==1;s=s.replace(a,b);q['messages'][0]['content']=s+marker+json.dumps(schema,ensure_ascii=False,indent=2);return q
for i in range(1,9):
 key='gate-'+str(i)+'-formatonly'
 for mode in ['control','index']:
  name='gate-'+str(i)+'-'+mode;req[name]=old[key] if mode=='control' else index_request(old[key]);expected[name]=gold[key];groups[name]='gate-'+mode
for key,r in old.items():
 if pre['groups'][key] in ['regression','orders']:
  name=key+'-index';req[name]=index_request(r);expected[name]=gold[key];groups[name]=pre['groups'][key]
for cid in ['O1','O2','O3','O4']:
 key=cid+'-formatonly'
 for mode in ['control','index']:
  name=cid+'-'+mode;req[name]=old[key] if mode=='control' else index_request(old[key]);expected[name]=gold[key];groups[name]='holdout-'+mode
for name,r in req.items():
 u=json.loads(r['messages'][1]['content']);g=expected[name];a,b=g['expectedSpan'];assert u['quote'][a:b]==g['expectedQuote'];assert u['candidateQuotes'][g['expectedRank']-1]==g['expectedQuote']
assert len(req)==74
for f,v in [('requests.json',req),('expected.PRIVATE.json',expected),('preflight.json',dict(groups=groups,maxRequests=74,gateRequests=16,conditionalRegression=30,conditionalOrders=20,conditionalHoldout=8,onlyOutputContractAndSchemaChanged=True,candidatesAndCriteriaFixed=True,codepointsVerified=True,noRetries=True))]:(out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'DESIGN.txt').write_text('対照=引用文字列出力、API enumあり、systemは元Schema。比較=1始まり候補番号出力。Schemaと出力契約だけ変更。指示の選択基準・入力・候補順・モデル・設定固定。位置情報除外済み候補での別方式評価。番号から候補への写像は送信前固定。正解不使用で変換し候補選択と範囲を採点。生番号応答も保存、候補番号の誤りは補正せず不合格。\n同じ8条件各版1回16件。比較8/8時のみ30回帰+20順、全50件合格時のみ固定O1-O4各版1回8件。最大74。結果後変更・追加試行なし。本体取り込みなし。\n')
bench=(base/'benchmark.mjs').read_text().replace("==='gate-formatonly'","==='gate-index'")
needle="writeFileSync(new URL(variant+'/content.raw.txt',root),raw.message.content);return raw.message.content;";assert needle in bench
adapter="""writeFileSync(new URL(variant+'/content.raw.txt',root),raw.message.content);
  if(!Object.hasOwn(body.format.properties,'candidateIndex'))return raw.message.content;
  const u=JSON.parse(body.messages.find(m=>m.role==='user').content),v=JSON.parse(raw.message.content);
  if(!v||typeof v!=='object'||Array.isArray(v)||Object.keys(v).length!==2||v.mentionId!==u.selectionTargetId||!Number.isInteger(v.candidateIndex)||v.candidateIndex<1||v.candidateIndex>u.candidateQuotes.length)throw Error('Invalid candidate index response');
  const mapped={mentionId:v.mentionId,selectedQuote:u.candidateQuotes[v.candidateIndex-1]};save(variant+'/mapped-response.json',mapped);return JSON.stringify(mapped);"""
bench=bench.replace(needle,adapter);(out/'benchmark.mjs').write_text(bench);(out/'run-temporary.py').write_text((base/'run-temporary.py').read_text());(out/'prepare.py').write_text(Path(__file__).read_text())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','preflight.json','DESIGN.txt','benchmark.mjs']},indent=2)+'\n')
print(out)

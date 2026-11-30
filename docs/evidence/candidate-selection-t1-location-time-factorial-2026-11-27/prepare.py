# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');out=base/'candidate-selection-t1-location-time-factorial-2026-11-27';out.mkdir(exist_ok=False)
src=base/'candidate-selection-main-time-removal-t1-t2-2026-11-27';q=json.loads((src/'requests.json').read_text())['T1-control'];req={};gold={};pre=[]
for place in [True,False]:
 for main in [True,False]:
  full='昨日'+('箱に' if place else '')+'入れた';short=full[2:];quote=full+'本を'+('今朝' if main else '')+'取り出した。';n=copy.deepcopy(q);d=json.loads(n['messages'][1]['content']);d['quote']=quote;d['candidateQuotes']=[full,short]
  target=d['nounMentions'][0];target['start']=len(full);target['end']=len(full)+1;assert quote[target['start']:target['end']]==target['coreQuote']=='本'
  for c in d['candidateQuotes']:assert quote.count(c)==1
  n['messages'][1]['content']=json.dumps(d,ensure_ascii=False);n['format']['properties']['selectedQuote']['enum']=d['candidateQuotes'];key='T1-place-'+str(int(place))+'-main-'+str(int(main));req[key]=n;gold[key]={'expectedQuote':full,'expectedSpan':[0,len(full)],'expectedRank':1};pre.append({'variant':key,'quote':quote,'candidateQuotes':d['candidateQuotes'],'expectedSpan':[0,len(full)]})
for f,v in [('requests.json',req),('expected.PRIVATE.json',gold),('preflight.PRIVATE.json',pre)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['run-temporary.py','benchmark.mjs']:(out/f).write_bytes((src/f).read_bytes())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','preflight.PRIVATE.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('T1の場所句箱に有無×主節今朝有無の4条件。全条件2候補、時間保持候補1位と同じ修飾から昨日を削除した候補2位。元3候補の入れた単独候補は、場所句削除時の重複を防ぐため全条件で候補2件に統一。よって以前の3候補の実行と直接同じ条件ではない。対象名詞本、入れた/取り出した、昨日、選択指示・Schema構造・モデル・生成設定は固定。原文・候補・期待値とコードポイント位置を送信前に固定。期待値は採点のみ。4条件各1回直列。入力を変えた原因探索であり、実入力の精度改善ではない。場所句除去は入れたの目的地を省略するため、自然さの変化もあり単一原因断定はしない。\n')
print(json.dumps(pre,ensure_ascii=False,indent=2))

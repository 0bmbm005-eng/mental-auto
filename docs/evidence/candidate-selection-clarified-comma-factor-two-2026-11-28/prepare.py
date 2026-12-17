import pathlib,json,copy,itertools,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent;prior=b/'candidate-selection-four-time-context-clarification-2026-11-28';qs=json.loads((prior/'requests.json').read_text());gs=json.loads((prior/'expected.PRIVATE.json').read_text());out={};gold={};fs={};notes=[]
for case,time in [('RGT1','昨日'),('RGT2','先週')]:
 base=qs[case];original=json.loads(base['messages'][1]['content']);expected=gs[case]['expectedQuote'];assert original['quote'].count(time+'、')==1
 for arm in ['comma','no-comma']:
  q=copy.deepcopy(base);d=copy.deepcopy(original)
  if arm=='no-comma':
   d['quote']=d['quote'].replace(time+'、',time,1);d['candidateQuotes']=[c.replace(time+'、',time) for c in d['candidateQuotes']];noun=d['nounMentions'][0]['coreQuote'];start=d['quote'].rindex(noun);d['nounMentions'][0].update(start=start,end=start+len(noun));q['format']['properties']['rankedQuotes']['items']['enum']=d['candidateQuotes'];e=expected.replace(time+'、',time)
  else:e=expected
  q['messages'][1]['content']=json.dumps(d,ensure_ascii=False,separators=(',',':'));start=d['quote'].index(e);assert d['quote'].count(e)==1;assert start+len(e)==d['nounMentions'][0]['start'];key=case+'-'+arm;out[key]=q;gold[key]={'expectedQuote':e,'expectedSpan':[start,start+len(e)],'expectedRank':d['candidateQuotes'].index(e)+1}
  for c in d['candidateQuotes']:assert d['quote'].count(c)==1
  f=copy.deepcopy(q);f['format']['properties']['rankedQuotes']['enum']=[list(x) for x in itertools.permutations(d['candidateQuotes'])];fs[key]=f
 assert out[case+'-comma']['messages'][0]==out[case+'-no-comma']['messages'][0]
 notes.append({'case':case,'singleFactor':'対象修飾の時間表現直後の読点1文字を削除。候補・API enum・コードポイント位置を同期。候補相対順は保持。','systemIdenticalAcrossArms':True,'routingNotRecomputed':True})
for f,v in [('requests.json',out),('fallback-requests.json',fs),('expected.PRIVATE.json',gold),('diff-check.json',notes)]: (p/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
runner=b/'candidate-selection-structural-fallback-nine-2026-11-28'
for f in ['benchmark.mjs','selection-guard.mjs','run-temporary.py','report.py']:(p/f).write_bytes((runner/f).read_bytes())
(p/'DESIGN.txt').write_text('明確化文のRGT1/RGT2で、修飾時間直後の読点の有無を比較。指示は読点あり版のまま両条件に固定しルーティングし直さない。各条件各1処理、RGT1あり→なし→RGT2あり→なしの4処理を直列。全件実行、ウォームアップなし、最大8HTTP。期待値は採点のみ、送信前に原文・候補順・期待値・位置を固定しコードポイント照合済み。形式不正だけで固定第2段、意味不合格で追加送信しない。旧結果は置換しない。条件を読点あり文から独立に再評価する新規比較であり、失敗への再試行ではない。語彙2件各1組だけで因果一般化しない。本体・通常設定・commit/push変更なし。一時サーバー停止。\n')
(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','fallback-requests.json','expected.PRIVATE.json','diff-check.json','selection-guard.mjs','DESIGN.txt']},indent=2)+'\n');print('4 conditions frozen; systems identical; input/candidate comma factor only')

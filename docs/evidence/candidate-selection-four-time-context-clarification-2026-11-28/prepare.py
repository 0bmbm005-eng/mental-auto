import pathlib,json,copy,itertools,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent;base=b/'candidate-selection-comma-routed-example-challenge-ten-2026-11-28';qs=json.loads((base/'requests.json').read_text());gs=json.loads((base/'expected.PRIVATE.json').read_text());out={};gold={};fallback={};notes=[]
newtexts={
'A1':'昨日棚にあった箱ではなく、今朝玄関にあった箱を昼に運んだ。',
'RGN1':'昨夜机にあった封筒ではなく、今朝棚にあった封筒を昼にしまった。',
'RGT1':'一昨日買った花瓶ではなく、昨日、台所にあった花瓶を今朝片付けた。',
'RGT2':'先々週借りた脚立ではなく、先週、倉庫で使った脚立を今日磨いた。'}
for case,text in newtexts.items():
 q=copy.deepcopy(qs[case]);d=json.loads(q['messages'][1]['content']);old=copy.deepcopy(d);noun=d['nounMentions'][0]['coreQuote'];start=text.rindex(noun);d['quote']=text;d['sourceId']=case+'-clarified';d['nounMentions'][0].update(start=start,end=start+len(noun));q['messages'][1]['content']=json.dumps(d,ensure_ascii=False,separators=(',',':'));g=copy.deepcopy(gs[case]);quote=g['expectedQuote'];assert text.count(quote)==1;g['expectedSpan']=[text.index(quote),text.index(quote)+len(quote)];assert g['expectedSpan'][1]==start
 spans=[]
 for c in d['candidateQuotes']:
  assert text.count(c)==1;st=text.index(c);assert text[st:st+len(c)]==c;spans.append({'quote':c,'start':st,'end':st+len(c)})
 assert q['messages'][0]==qs[case]['messages'][0] and q['format']==qs[case]['format']
 for f in ['model','think','stream','options']:assert q[f]==qs[case][f]
 out[case]=q;gold[case]=g;f=copy.deepcopy(q);f['format']['properties']['rankedQuotes']['enum']=[list(t) for t in itertools.permutations(d['candidateQuotes'])];fallback[case]=f
 notes.append({'caseId':case,'original':old,'clarified':d,'candidateSpans':spans,'expected':g,'interpretationLimit':'元の期待値は維持。文頭時間が主動作に掛かる読みの可能性を一意に排除したとの独立評価はない。対比と主動作時点の追加は複数の変更であり原因分離実験ではない。','changes':'対象を時間で対比する「ではなく」を追加。A1/RGN1は第一動作を対比側の修飾に置換し主動作を昼と明記。RGT1/RGT2は別の過去時点の対象を対比側に追加。既存の「ではなく」時の保持指示が発火し得る。'})
for f,x in [('requests.json',out),('fallback-requests.json',fallback),('expected.PRIVATE.json',gold),('readings-and-preflight.json',notes)]: (p/f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
runner=b/'candidate-selection-structural-fallback-nine-2026-11-28'
for f in ['benchmark.mjs','run-temporary.py','selection-guard.mjs','report.py']:(p/f).write_bytes((runner/f).read_bytes())
(p/'DESIGN.txt').write_text('失敗4件について時間対比と主動作時点を明記した新文4件を送信前固定。元の候補文言・相対順を保持しコードポイント照合。元の読点条件付き例文/順位付け/構造不正時だけの固定第2段を維持。モデルと生成設定固定。各1処理・全件実行・ウォームアップなし・最大8HTTP。期待値は採点のみ。旧応答を対照の保存結果として参照し再実行しない。旧期待値/結果は変更しない。対比追加など複数要因を変えるので曖昧さが原因かは判定保留。全件合格でもプロンプトの精度改善や採用を意味しない。本体変更/通常設定変更/commit/pushなし。一時サーバー停止。\n')
(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','fallback-requests.json','expected.PRIVATE.json','readings-and-preflight.json','selection-guard.mjs','DESIGN.txt']},indent=2)+'\n');print({'cases':len(out),'candidateOrderUnchanged':True,'modelAndSettingsUnchanged':True,'allSpansChecked':True})

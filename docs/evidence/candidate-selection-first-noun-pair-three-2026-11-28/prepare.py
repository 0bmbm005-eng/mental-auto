# coding: utf-8
import pathlib,json,copy,itertools,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent;out={};fs={};gold={};diff=[]
for case,folder,old,new in [('RGN1','candidate-selection-comma-routed-example-challenge-ten-2026-11-28','封筒','書類'),('DHT4','candidate-selection-duration-heldout-four-2026-11-28','鞄','箱'),('RGN2','candidate-selection-comma-routed-example-challenge-ten-2026-11-28','脚立','台車')]:
 root=b/folder;base=json.loads((root/'requests.json').read_text())[case];g=json.loads((root/'expected.PRIVATE.json').read_text())[case];d=json.loads(base['messages'][1]['content']);assert len(old)==len(new) and d['quote'].count(old)==2;target=d['nounMentions'][0];assert d['quote'][target['start']:target['end']]==old
 for arm in ['same','different']:
  q=copy.deepcopy(base);v=copy.deepcopy(d)
  if arm=='different':v['quote']=v['quote'].replace(old,new,1)
  assert v['quote'][target['start']:target['end']]==old;assert v['quote'][g['expectedSpan'][0]:g['expectedSpan'][1]]==g['expectedQuote']
  for c in v['candidateQuotes']:assert v['quote'].count(c)==1
  q['messages'][1]['content']=json.dumps(v,ensure_ascii=False,separators=(',',':'));key=case+'-'+arm;out[key]=q;gold[key]=g;f=copy.deepcopy(q);f['format']['properties']['rankedQuotes']['enum']=[list(x) for x in itertools.permutations(v['candidateQuotes'])];fs[key]=f
 a=copy.deepcopy(out[case+'-same']);z=copy.deepcopy(out[case+'-different']);v=json.loads(z['messages'][1]['content']);v['quote']=d['quote'];z['messages'][1]['content']=json.dumps(v,ensure_ascii=False,separators=(',',':'));assert a==z;diff.append({'caseId':case,'firstNounBefore':old,'firstNounAfter':new,'onlyFirstNounChanged':True,'targetAndSpansUnchanged':True})
for f,v in [('requests.json',out),('fallback-requests.json',fs),('expected.PRIVATE.json',gold),('diff-check.json',diff)]: (p/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
base=b/'candidate-selection-structural-fallback-nine-2026-11-28'
for f in ['benchmark.mjs','run-temporary.py','report.py','selection-guard.mjs']:(p/f).write_bytes((base/f).read_bytes())
(p/'DESIGN.txt').write_text('最初の名詞だけを同じコードポイント長の別名詞に変更。対象名詞/候補文言と順序/全位置/指示/Schema/モデル/生成設定固定。RGN1/DHT4は保存失敗、RGN2は保存成功。各条件各1処理、same→differentの順で3組、全件実行。最大12HTTP。期待値は採点のみ。完了した順位配列の構造不正だけ固定第2段。意味正誤による再送なし。既存T8/A1/A3実験は再実行しない。語彙変更の効果と反復の効果を完全には分離できず一般因果の証明ではない。原文の変更を本体の解決策として採用しない。ウォームアップなし。本体/通常設定/commit/push変更なし。一時サーバー停止。\n')
(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','fallback-requests.json','expected.PRIVATE.json','diff-check.json','DESIGN.txt','selection-guard.mjs']},indent=2)+'\n');print('6 conditions frozen and verified')

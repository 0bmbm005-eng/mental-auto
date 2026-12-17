import pathlib,json,copy,itertools,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent;src=b/'candidate-selection-comma-routed-example-challenge-ten-2026-11-28';common=b/'candidate-selection-comma-routed-example-common43-2026-11-28';helper=b/'candidate-selection-structural-fallback-nine-2026-11-28'
assert not (p/'temporary-server.pid.json').exists()
qs=json.loads((src/'requests.json').read_text());g=json.loads((src/'expected.PRIVATE.json').read_text());cq=json.loads((common/'requests.json').read_text());cg=json.loads((common/'expected.PRIVATE.json').read_text())
for k in ['C038','C021','C006']:
 d=json.loads(cq[k]['messages'][1]['content']);case=d['sourceId'];qs[case]=cq[k];g[case]=cg[k]
# B3 is not in common43; use the saved control from the fixed placement comparison.
a=b/'candidate-selection-main-time-example-placement-ten-2026-11-28';qs['B3']=json.loads((a/'requests.json').read_text())['B3-control'];g['B3']=json.loads((a/'expected.PRIVATE.json').read_text())['B3-control']
old='原文quoteと位置指定されたnounMentionsを読み、selectionTargetIdの名詞出現に直接かかる前置修飾の全範囲を最も正確に表す引用をcandidateQuotesの全候補を、対象名詞の修飾として適切な順に並べてください。'
new='原文quoteと位置指定されたnounMentionsを読み、candidateQuotesの全候補を、selectionTargetIdが指す名詞出現に直接かかる前置修飾の全範囲として適切な順に並べてください。'
out={};gold={};fallback={};diff=[]
for case,q in qs.items():
 d=json.loads(q['messages'][1]['content']);e=g[case];assert d['quote'][e['expectedSpan'][0]:e['expectedSpan'][1]]==e['expectedQuote']
 for c in d['candidateQuotes']:assert d['quote'].count(c)==1
 assert q['messages'][0]['content'].count(old)==1
 v=copy.deepcopy(q);v['messages'][0]['content']=v['messages'][0]['content'].replace(old,new,1)
 revert=copy.deepcopy(v);revert['messages'][0]['content']=revert['messages'][0]['content'].replace(new,old,1);assert revert==q
 for arm,body in [('control',q),('reworded',v)]:
  key=case+'-'+arm;out[key]=body;gold[key]=e;f=copy.deepcopy(body);f['format']['properties']['rankedQuotes']['enum']=[list(x) for x in itertools.permutations(d['candidateQuotes'])];fallback[key]=f
 diff.append({'caseId':case,'onlyChange':'system opening sentence','before':old,'after':new,'codepointCheck':True})
for f,x in [('requests.json',out),('fallback-requests.json',fallback),('expected.PRIVATE.json',gold),('diff-check.json',diff)]: (p/f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
for f in ['benchmark.mjs','run-temporary.py','selection-guard.mjs']: (p/f).write_bytes((helper/f).read_bytes())
(p/'DESIGN.txt').write_text('順位付け指示冒頭1文の文法整理だけを比較。既知10件＋T3/F2/M/B3の固定14件、各条件各1処理、計28処理。候補/期待値/全リクエストを事前固定。入力/候補順/Schema/モデル/設定は固定。両条件とも完了応答の形式不正だけで固定全順列Schemaの第2段を最大1回使う既存手順。意味不合格で再送しない。期待値は採点のみ。全14件合格かつ退行ゼロの場合だけ後続共通43件へ進み、失敗があってもこの28処理は完走。既知失敗に合わせた探索であり一般精度を主張しない。通常設定/本体/commit/push変更なし。終了後一時サーバー停止。\n')
(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','fallback-requests.json','expected.PRIVATE.json','diff-check.json','selection-guard.mjs','DESIGN.txt']},indent=2)+'\n');print({'cases':len(qs),'conditions':len(out),'onlyChangeVerified':True})

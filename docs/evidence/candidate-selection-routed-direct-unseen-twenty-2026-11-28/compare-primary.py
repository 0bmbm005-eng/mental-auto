import pathlib,json
p=pathlib.Path(__file__).resolve().parent
def load(f):return json.loads((p/f).read_text())
rows=load('results.json');qs=load('requests.json');gold=load('expected-for-run.PRIVATE.json');details=[]
for row in rows:
 k=row['variant'];inp=json.loads(qs[k]['messages'][1]['content']);raw=load(k+'/primary.response.raw.json');v=json.loads(raw['message']['content']);g=gold[k]
 assert set(v)=={'mentionId','selectedQuote'} and v['mentionId']==inp['selectionTargetId'] and v['selectedQuote'] in inp['candidateQuotes']
 start=inp['quote'].index(v['selectedQuote']);end=start+len(v['selectedQuote']);primaryPass=v['selectedQuote']==g['expectedQuote'] and [start,end]==g['expectedSpan']
 details.append({'condition':k,'sourceId':inp['sourceId'],'primaryQuote':v['selectedQuote'],'primarySpan':[start,end],'primaryRank':inp['candidateQuotes'].index(v['selectedQuote'])+1,'primaryPass':primaryPass,'finalSelection':row.get('selection'),'finalPass':row['pass'],'fallbackUsed':row['usedFallback'],'improved':not primaryPass and row['pass'],'regressed':primaryPass and not row['pass']})
s={'executedConditions':len(rows),'primaryPass':sum(x['primaryPass'] for x in details),'routedPass':sum(x['finalPass'] for x in details),'improved':[x['condition'] for x in details if x['improved']],'regressed':[x['condition'] for x in details if x['regressed']],'extraRoleRequests':sum(x['fallbackUsed'] for x in details),'usesSamePrimaryResponses':True,'additionalHttpRequestsForThisAnalysis':0}
(p/'primary-vs-routed.json').write_text(json.dumps({'summary':s,'conditions':details},ensure_ascii=False,indent=2)+'\n')
(p/'primary-vs-routed.txt').write_text('同じ保存済み一次応答を、直接採用した場合と位置不一致時に役割分類へ切り替えた最終結果の比較。一次応答を新たに再送した比較ではなく、HTTP追加なしの採点分析。モデル・原文・候補・一次応答は共通。速度の比較には使わない。\n'+json.dumps(s,ensure_ascii=False)+'\n')
print(json.dumps(s,ensure_ascii=False))

import pathlib,json,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent;rows=[];sources={}
for folder in ['candidate-selection-comma-routed-example-common43-2026-11-28','candidate-selection-comma-routed-example-challenge-ten-2026-11-28']:
 q=json.loads((b/folder/'requests.json').read_text());g=json.loads((b/folder/'expected.PRIVATE.json').read_text())
 sources[folder]={f:hashlib.sha256((b/folder/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json']}
 for key,request in q.items():
  d=json.loads(request['messages'][1]['content']);target=next(m for m in d['nounMentions'] if m['mentionId']==d['selectionTargetId']);eligible=[]
  for c in d['candidateQuotes']:
   assert d['quote'].count(c)==1
   start=d['quote'].index(c);end=start+len(c)
   assert d['quote'][start:end]==c
   if end==target['start']:eligible.append((c,start,end))
  assert eligible
  chosen=max(eligible,key=lambda t:len(t[0]));gold=g[key]
  rows.append({'folder':folder,'key':key,'caseId':d['sourceId'],'selection':chosen,'expected':gold,'pass':chosen[0]==gold['expectedQuote'] and list(chosen[1:])==gold['expectedSpan']})
summary={'requestsScored':len(rows),'pass':sum(r['pass'] for r in rows),'fail':sum(not r['pass'] for r in rows),'newInferenceRequests':0,'adopted':False}
(p/'source-hashes.json').write_text(json.dumps(sources,indent=2)+'\n');(p/'results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n');(p/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
lines=['対象名詞に接する最長候補を選ぶ案のオフライン安全監査。',json.dumps(summary,ensure_ascii=False),'対象53入力を全件採点。モデル応答は生成・修正しない。長さでの選択に期待値は使わず、期待値は採点のみ。重複構造を含み一般精度の証明ではない。']
for r in rows:
 if not r['pass']:lines.append(json.dumps(r,ensure_ascii=False))
lines.append('1件でも失敗した場合、この最長化規則を救済として採用しない。本体変更・サーバー起動・追加推論・commit/pushなし。');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))

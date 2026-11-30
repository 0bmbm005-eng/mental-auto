# coding: utf-8
import json, pathlib, hashlib, csv
ROOT=pathlib.Path(__file__).resolve().parents[3]
BASE=ROOT/'docs/evidence'; OUT=pathlib.Path(__file__).resolve().parent
names=['modifier-chain-one-sentence','candidate-span-metadata','explicit-candidate-checks','checks-main-clause-rule']
def read(p): return json.loads(p.read_text())
def digest(v): return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def save(n,v): (OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
rows=[]; fixtures={}; hashes={}; summary=[]
for name in names:
 folder=BASE/('candidate-selection-'+name+'-ab-2026-11-27')
 req=read(folder/'requests.json'); gold=read(folder/'expected.PRIVATE.json'); results=read(folder/'results.json')
 for f in ['requests.json','expected.PRIVATE.json','results.json']:
  hashes[str((folder/f).relative_to(ROOT))]=hashlib.sha256((folder/f).read_bytes()).hexdigest()
 for r in results:
  key=r['variant']; q=req[key]; data=json.loads(next(m['content'] for m in q['messages'] if m['role']=='user')); g=gold[key]
  core={k:data[k] for k in ['sourceId','quote','nounMentions','selectionTargetId','candidateQuotes']}
  ident=digest(core)
  assert data['quote'][slice(*g['expectedSpan'])]==g['expectedQuote']
  assert g['expectedQuote'] in data['candidateQuotes']
  for candidate in data['candidateQuotes']: assert data['quote'].count(candidate)==1
  target=next(n for n in data['nounMentions'] if n['mentionId']==data['selectionTargetId'])
  assert data['quote'][target['start']:target['end']]==target['coreQuote']
  fixture={'input':core,'expectedQuote':g['expectedQuote'],'expectedSpan':g['expectedSpan']}
  if ident in fixtures: assert fixtures[ident]==fixture
  fixtures[ident]=fixture
  s=r.get('selection',{}); matched=(r.get('ok') is True and s.get('mentionId')==data['selectionTargetId'] and s.get('selectedQuote')==g['expectedQuote'] and [s.get('start'),s.get('end')]==g['expectedSpan'])
  assert matched==r['pass'],(name,key)
  rows.append({'experiment':name,'condition':key.rsplit('-',1)[-1],'caseId':r['caseId'],'fixtureHash':ident,'requestHash':digest(q),'pass':matched,'selectedQuote':s.get('selectedQuote'),'span':[s.get('start'),s.get('end')],'rank':s.get('rank'),'seconds':r['wallSeconds'],'requestFile':str((folder/'requests.json').relative_to(ROOT)),'requestKey':key})
 # Paired comparison only; no mixing different denominators.
 conditions=list(dict.fromkeys(x['condition'] for x in rows if x['experiment']==name))
 a,b=conditions
 ra={x['caseId']:x for x in rows if x['experiment']==name and x['condition']==a}; rb={x['caseId']:x for x in rows if x['experiment']==name and x['condition']==b}
 assert ra.keys()==rb.keys()
 for k in ra: assert ra[k]['fixtureHash']==rb[k]['fixtureHash']
 summary.append({'experiment':name,'controlPass':sum(x['pass'] for x in ra.values()),'comparisonPass':sum(x['pass'] for x in rb.values()),'total':len(ra),'improved':[k for k in ra if not ra[k]['pass'] and rb[k]['pass']],'regressed':[k for k in ra if ra[k]['pass'] and not rb[k]['pass']]})
# Cross-run comparison verifies exact core input equality, not merely case IDs.
for case in ['T1','T2','T8','M','I','F4','H1','N1']:
 assert len({r['fixtureHash'] for r in rows if r['caseId']==case})==1
save('fixtures.PRIVATE.json',fixtures);save('observations.json',rows);save('paired-summary.json',summary);save('source-hashes.json',hashes)
with (OUT/'matrix.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['caseId']+names)
 for case in ['T1','T2','T8','M','I','F4','H1','N1']:
  w.writerow([case]+[' / '.join(('PASS' if r['pass'] else 'FAIL')+': '+str(r['selectedQuote']) for r in rows if r['caseId']==case and r['experiment']==name) for name in names])
lines=['共通8ケース・保存結果監査（新規推論なし）','', '各欄は同じ実験内の対照→比較。異なる母数の成功数は合算しない。']
for s in summary: lines.append(f"{s['experiment']}: {s['controlPass']}/{s['total']} → {s['comparisonPass']}/{s['total']}、改善={s['improved']}、退行={s['regressed']}")
lines+=['','全64観測を保存結果から再採点。各実験の対照・比較で原文・対象位置・候補文言・候補順・期待値が同一であることを確認。8ケースは実験間でも同一。','モデル出力の追加生成・補正・再試行なし。生応答は既存証拠フォルダに保持し、元リクエスト・採点記録のSHA256を保存。','結論: 8/8を満たす追加指示はない。局所的改善と退行が併存し、採用しない。','次の固定ゲート: T1/T2/T8/M/I/F4/H1/N1。全件合格し、既存成功ケースに退行がないことを必要条件とする。','T2は入れ子修飾全体を含む既存採点方針を維持。曖昧なK3はこの8件に含まれず、過去の不合格を消していない。','この8件は開発既知ケース。未知データの精度や原因の断定には使わない。','本体変更・通常Ollama設定変更・commit・pushなし。']
(OUT/'REPORT.txt').write_text('\n'.join(lines)+'\n')
print('\n'.join(lines))

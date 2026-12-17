import pathlib,json,hashlib
p=pathlib.Path(__file__).resolve().parent
load=lambda f:json.loads((p/f).read_text())
r=load('results.json');qs=load('requests.json');g=load('expected.PRIVATE.json');c=load('cleanup.json');assert len(r)==len(qs)==16 and c['temporaryPortClosed'] and c['usualVersionUnchanged']
for f,h in load('frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h
arms={a:[x for x in r if x['variant'].endswith('-'+a)] for a in ['control','reworded']};index={x['variant']:x for x in r};improved=[];regressed=[];fail=[]
for x in r:
 z=x.get('selection');e=g[x['variant']];score=bool(x['ok'] and z and z['selectedQuote']==e['expectedQuote'] and [z['start'],z['end']]==e['expectedSpan']);assert score==x['pass']
 if not score:fail.append({'variant':x['variant'],'actual':z,'expected':e,'error':x.get('error')})
for k in qs:
 if k.endswith('-control'):
  case=k[:-8];a=index[k];b=index[case+'-reworded']
  if not a['pass'] and b['pass']:improved.append(case)
  if a['pass'] and not b['pass']:regressed.append(case)
s={'casesPerCondition':8,'controlPass':sum(x['pass'] for x in arms['control']),'rewordedPass':sum(x['pass'] for x in arms['reworded']),'improved':improved,'regressed':regressed,'httpRequests':sum(x['requestsSent'] for x in r),'adopted':False};s['eligibleForCommon43']=s['rewordedPass']==8 and not regressed and bool(improved)
lines=['時間表現の係り先を確認する選択基準1文の追加比較。JST2026-11-28。',json.dumps(s,ensure_ascii=False),'前回の失敗を参照した探索的設計。固定8件各条件1回、対照→変更版の順で全件実行。旧試行の失敗を再採点・置換しない。入力/候補順/Schema/モデル/生成設定/既存例文と読点ルーティングは固定。両段とも同じ追加基準差分のみ。意味判定は追加送信に使わない。']
for x in r:lines.append(json.dumps({'variant':x['variant'],'selection':x.get('selection'),'pass':x['pass'],'requestsSent':x['requestsSent'],'usedFallback':x['usedFallback'],'wallSeconds':x['wallSeconds']},ensure_ascii=False))
lines+=['不合格の詳細:',json.dumps(fail,ensure_ascii=False),'変更版8/8・退行なし・改善ありの場合だけ共通43件へ進む。それ以外は新たな推論を自動追加せず、失敗分析を保存する。全件合格でも一般精度の証明ではない。','一時サーバー停止済み、通常設定維持。本作業で本体変更/commit/pushなし。']
(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'failure-analysis.json').write_text(json.dumps(fail,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');print(json.dumps(s,ensure_ascii=False))

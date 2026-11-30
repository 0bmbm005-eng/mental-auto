# coding: utf-8
import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');qs=load('requests.json');fs=load('fallback-requests.json');gold=load('expected.PRIVATE.json');cleanup=load('cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualVersionUnchanged'];assert [x['variant'] for x in r]==list(qs)[:len(r)]
for f,h in load('frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h
if len(r)<len(qs):assert not r[-1]['pass'] and load('early-stop.json')['executed']==len(r)
for k,q in qs.items():
 f=copy.deepcopy(fs[k]);f['format']['properties']['rankedQuotes'].pop('enum');assert f==q
s={'plannedCases':len(qs),'executedCases':len(r),'pass':sum(x['pass'] for x in r),'unrun':len(qs)-len(r),'httpRequests':sum(x['requestsSent'] for x in r),'fallbackCases':[x['variant'] for x in r if x['usedFallback']],'failedCases':[x['variant'] for x in r if not x['pass']],'adopted':False};s['eligibleForNextValidation']=len(r)==len(qs) and s['pass']==len(qs)
lines=['形式不正の場合だけ固定の第2段を使う処理。JST 2026-11-28。',json.dumps(s,ensure_ascii=False),'第1段は通常順位付け、第2段は全順列enum。両段の全文を事前固定。完了した第1段の構造不正だけで第2段を実行。期待値・意味正誤を追加送信の判定に使わない。第2段は最大1回。通常配列の誤引用や打切りを救済しない。従来の各1回比較とは別プロトコルで追加送信数も記録。']
for x in r:
 key=x['variant'];d=json.loads(qs[key]['messages'][1]['content']);z=x.get('selection');g=gold[key];trigger=load(key+'/trigger.json') if (p/key/'trigger.json').exists() else None
 if trigger:
  raw=load(key+'/primary.response.raw.json');v=None
  try:v=json.loads(raw['message']['content'])
  except Exception:pass
  valid=bool(isinstance(v,dict) and set(v)=={'mentionId','rankedQuotes'} and v['mentionId']==d['selectionTargetId'] and isinstance(v['rankedQuotes'],list) and len(v['rankedQuotes'])==len(d['candidateQuotes']) and len(set(v['rankedQuotes']))==len(d['candidateQuotes']) and set(v['rankedQuotes'])==set(d['candidateQuotes']));assert trigger['primaryRankingValid']==valid and x['usedFallback']==(not valid) and not trigger['triggerUsesExpectedAnswer'];assert x['requestsSent']==(2 if not valid else 1)
 score=bool(x['ok'] and z and z['selectedQuote']==g['expectedQuote'] and [z['start'],z['end']]==g['expectedSpan']);assert x['pass']==score
 selection=f"{z['selectedQuote']} [{z['start']},{z['end']}) 元候補{z['rank']}位" if z else '選択未成立: '+x.get('error','unknown');lines.append(f"{key}: {selection} / {'合格' if score else '不合格'} / HTTP {x['requestsSent']}回 / 第2段={x['usedFallback']} / {x['wallSeconds']:.3f}秒")
lines+=['送信前に固定した未見4文の評価。既知構造を使った設計であり一般精度の証明ではない。全件合格のときだけ次の検証へ進む。難例と新規文を確認する前に採用しない。','一時サーバー停止済み。保存応答の補正/意味誤選択に基づく追加送信/本体変更/通常設定変更/commit/pushなし。'];(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))

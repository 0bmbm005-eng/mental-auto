# coding: utf-8
import pathlib,json,hashlib
p=pathlib.Path(__file__).resolve().parent;other=p.with_name('candidate-selection-t3-one-factor-diagnostic-remaining-three-2026-11-28');load=lambda d,f:json.loads((d/f).read_text());qs=load(p,'requests.json');gold=load(p,'expected.PRIVATE.json');r=load(p,'results.json')+load(other,'results.json');assert [x['variant'] for x in r]==['original','time','verb','noun']
for d in [p,other]:
 c=load(d,'cleanup.json');assert c['temporaryPortClosed'] and c['usualVersionUnchanged']
 for f,h in load(d,'frozen-hashes.json').items():assert hashlib.sha256((d/f).read_bytes()).hexdigest()==h
for f in ['requests.json','fallback-requests.json','expected.PRIVATE.json']:
 source=load(p,f);remaining=load(other,f);assert all(source[k]==v for k,v in remaining.items())
s={'diagnosticCases':4,'pass':sum(x['pass'] for x in r),'httpRequests':sum(x['requestsSent'] for x in r),'originalRepeated':False,'deviation':'Original runner retained early stop. Only 3 previously unsent frozen cases executed in continuation folder.','adopted':False,'diagnosticOnly':True};lines=['T3の1語ずつ変更する入力診断：固定4条件、各処理1回。JST 2026-11-28。',json.dumps(s,ensure_ascii=False),'元スクリプトの早期停止条件が残ったため原文1件で停止。原文は再実行せず、事前固定済み未実行3件を別フォルダで実行。リクエスト全文の同一性を確認し、ここで4条件を統合報告。','原文/時間語のみ/動詞のみ/対象名詞のみを変更し、候補順と指示・モデル・生成設定・処理を固定。変化に合わせた候補文言・位置・enumは送信前固定、コードポイント照合。期待値は採点専用。']
for x in r:
 k=x['variant'];z=x['selection'];g=gold[k];assert x['pass']==(z['selectedQuote']==g['expectedQuote'] and [z['start'],z['end']]==g['expectedSpan']);d=json.loads(qs[k]['messages'][1]['content']);lines.append(f"{k}: 原文={d['quote']} / 期待={g['expectedQuote']} {g['expectedSpan']} / 実際={z['selectedQuote']} [{z['start']},{z['end']}) 候補{z['rank']}位 / {'合格' if x['pass'] else '不合格'}")
lines+=['今回の4条件では昨夜から昨日への変更のみ合格。語彙・文脈への依存を示す限定観測で、一般的な原因や精度改善を証明しない。原文を変える対処は採用しない。','2つの一時サーバー停止確認。第2段使用なし、保存応答補正/本体変更/通常設定変更/commit/pushなし。'];(p/'results.combined.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))

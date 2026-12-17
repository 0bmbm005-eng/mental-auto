# coding: utf-8
import pathlib,json,hashlib,statistics,datetime
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());rows=load('results.json');g=load('expected.PRIVATE.json');c=load('cleanup.json');assert len(rows)==16 and c['temporaryPortClosed'] and c['usualVersionUnchanged']
a={r['caseId']:r for r in rows if r['mode']=='control'};b={r['caseId']:r for r in rows if r['mode']=='two-stage'};summary={'controlPass':sum(r['pass'] for r in a.values()),'twoStagePass':sum(r['pass'] for r in b.values()),'casesPerMethod':8,'improved':[k for k in a if not a[k]['pass'] and b[k]['pass']],'regressed':[k for k in a if a[k]['pass'] and not b[k]['pass']],'controlTotalSeconds':sum(r['wallSeconds'] for r in a.values()),'twoStageTotalSeconds':sum(r['wallSeconds'] for r in b.values()),'controlMedianCaseSeconds':statistics.median(r['wallSeconds'] for r in a.values()),'twoStageMedianCaseSeconds':statistics.median(r['wallSeconds'] for r in b.values()),'requestsSent':sum(r['requestsSent'] for r in rows),'adopted':False}
summary['timing']={mode:{'totalSeconds':sum(x['wallSeconds'] for x in rows if x['mode']==mode),'medianCaseSeconds':statistics.median(x['wallSeconds'] for x in rows if x['mode']==mode)} for mode in ['control','two-stage']}
summary['requestsSent']=sum(x['requestsSent'] for x in rows)
lines=['修飾動作・時点の構造化→固定候補選択: 2段階比較','準備フォルダ日付は2026-11-27、実行日は結果のsendUtc/completeUtcを正とする。',json.dumps(summary,ensure_ascii=False),'各ケース各方式1回。第1段階の意味的誤判定は補正せずそのまま第2段階へ渡した。型・原文内引用・対象ID・完了条件を検証し、不正時は失敗として次段階を送らない。期待値は採点のみ。']
for case in a:
 lines.append('\n'+case)
 for r in [a[case],b[case]]:
  s=r['selection'];expected=g[case]
  passed=(r['error'] is None and s is not None and s['mentionId']==json.loads(load('requests.json')[case+'-control']['messages'][1]['content'])['selectionTargetId'] and s['selectedQuote']==expected['expectedQuote'] and [s['start'],s['end']]==expected['expectedSpan']);assert passed==r['pass']
  lines.append(f"{r['mode']}: {s} / {'合格' if r['pass'] else '不合格'} / {r['wallSeconds']:.3f}秒 / error={r['error']}")
  if r['mode']=='two-stage':lines.append('第1段階出力: '+json.dumps(r['analysis'],ensure_ascii=False))
for f in p.rglob('completion.json'):
 status=json.loads(f.read_text());assert status['complete'],str(f)
lines+=['','時間はケースごとに最初の送信から最終受信まで。対照8件と2段階8件の合計・ケース中央値を併記するが、ウォームアップを分離せず各1回のため厳密な速度比較ではない。','8/8未達または退行があれば本体採用は保留、後続43件は実行しない。各段階の意味判定を独立に正解ラベルで採点したものではなく、最終引用と範囲を採点した。','全試行の入力・リクエスト・生応答・第1段階解析・採点・時刻・ログを保存。一時サーバー停止済み。通常設定・本体変更、追加試行、commit、pushなし。']
(p/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))

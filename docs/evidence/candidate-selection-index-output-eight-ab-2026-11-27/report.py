# coding: utf-8
import json,pathlib,hashlib
p=pathlib.Path(__file__).resolve().parent;r=json.loads((p/'results.json').read_text());assert len(r)==16
q={x['caseId']:x for x in r if x['variant'].endswith('-quote')};n={x['caseId']:x for x in r if x['variant'].endswith('-index')};c=json.loads((p/'cleanup.json').read_text());assert c['temporaryPortClosed'] and c['usualVersionUnchanged']
summary={'quotePass':sum(x['pass'] for x in q.values()),'indexPass':sum(x['pass'] for x in n.values()),'totalPerCondition':8,'improved':[k for k in q if not q[k]['pass'] and n[k]['pass']],'regressed':[k for k in q if q[k]['pass'] and not n[k]['pass']]}
lines=['候補文字列出力 vs 候補番号出力: 固定8件、各条件1回',json.dumps(summary,ensure_ascii=False),'候補内容・順序・入力原文・対象・選択基準・モデル・生成設定は固定。出力指示とAPI/埋込Schemaを番号形式に変更。正解情報は採点のみ。番号は1始まりで固定候補へ機械的に対応づけ、応答の修正や再試行は行わない。']
for x in r:
 s=x['selection'];lines.append(x['variant']+': '+str(s)+' / '+('合格' if x['pass'] else '不合格')+(' / '+str(x['error']) if x['error'] else ''))
lines+=['8/8件未達または退行がある場合は後続の43件評価へ進めず、本体採用は保留。今回の8件は難例を含む既知例であり一般精度ではない。','一時サーバー停止済み。通常設定・本体変更、追加試行、commit、pushなし。']
(p/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))

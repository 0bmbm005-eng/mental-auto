# -*- coding: utf-8 -*-
from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent;P=O.with_name('candidate-selection-new-four-parallel-two-2026-11-26')
def read(p):return json.loads(p.read_text())
s=read(O/'summary.json');old=read(P/'summary.json');gold=read(O/'expected.PRIVATE.json');per={}
for k in ['P','Q','R','S']:
 per[k]={'expectedQuote':gold[k]['expectedQuote'],'expectedSpan':gold[k]['expectedSpan']}
 for m in ['A','B']:
  rows=[read(O/f'set-{i}'/m/'evaluation.json')['cases'][k] for i in range(1,4)];per[k][m]={'passCount':sum(r['pass'] for r in rows),'results':rows}
comparison={'cases':per,'previousSavedResult':old,'currentResult':s,'note':'前回は別実行の保存結果。旧指示の対照を今回は再実行していない。今回A/Bとも名詞除外1文追加済み。'}
(O/'comparison-previous.json').write_text(json.dumps(comparison,ensure_ascii=False,indent=2)+'\n')
lines=['','今回のケース別合格数（各方式3回）']
for k,r in per.items():lines.append(f"{k}: 期待引用={r['expectedQuote']} {r['expectedSpan']}、A={r['A']['passCount']}/3、B={r['B']['passCount']}/3")
lines += [f"前回保存結果：A={old['A']['passCount']}/12、B={old['B']['passCount']}/12、中央値短縮={old['medianSavingSeconds']:.6f}秒（{old['medianSavingPercent']:.3f}%）。",'旧指示は今回再実行していないため、前回との比較は別実行の保存結果との比較。']
if per['R']['A']['passCount']==3 and per['R']['B']['passCount']==3:lines.append('Rの改善を直列・2件並行の各3回で再現。')
if all(per[k][m]['passCount']==3 for k in ['P','Q','S'] for m in ['A','B']):lines.append('P/Q/Sの時間表現を全測定で保持。')
with (O/'REPORT.txt').open('a') as f:f.write('\n'.join(lines)+'\n')
(O/'manifest-sha256.json').write_text(json.dumps({str(f.relative_to(O)):hashlib.sha256(f.read_bytes()).hexdigest() for f in O.rglob('*') if f.is_file() and f.name!='manifest-sha256.json'},indent=2)+'\n');print('\n'.join(lines))

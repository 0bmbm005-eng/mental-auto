# -*- coding: utf-8 -*-
from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
assert all(hashlib.sha256((O/f).read_bytes()).hexdigest()==h for f,h in read(O/'frozen-input-hashes.json').items())
summary=read(O/'summary.json');old=read(O.with_name('candidate-selection-temp-server-parallel-two-2026-11-26')/'summary.json');prior=read(O.with_name('candidate-selection-pqrs-noun-exclusion-parallel-two-2026-11-26')/'summary.json');gold=read(O/'expected.PRIVATE.json');counts={}
for k in ['L','M','V','I']:
 counts[k]={mode:sum(read(O/f'set-{n}'/mode/'evaluation.json')['cases'][k]['pass'] for n in range(1,4)) for mode in ['A','B']}
lines=['','名詞除外1文追加後のケース別回帰確認（各方式3回）']
for k,c in counts.items():lines.append(f"{k}: {gold[k]['expectedQuote']} {gold[k]['expectedSpan']}、A={c['A']}/3、B={c['B']}/3")
lines += [f"追加前の保存結果：A={old['A']['passCount']}/12、B={old['B']['passCount']}/12、中央値短縮={old['medianSavingSeconds']:.6f}秒（{old['medianSavingPercent']:.3f}%）。旧指示は今回は再実行していない。",f"P/Q/R/Sの別測定はA={prior['A']['passCount']}/12、B={prior['B']['passCount']}/12。今回と合わせた固定8ケースの合計はA={summary['A']['passCount']+prior['A']['passCount']}/24、B={summary['B']['passCount']+prior['B']['passCount']}/24。2つの独立した4件群の測定であり8件同時実行は未検証。"]
with (O/'REPORT.txt').open('a') as f:f.write('\n'.join(lines)+'\n')
(O/'regression-review.json').write_text(json.dumps({'casePassCounts':counts,'previousWithoutSentence':old,'separatePQRSMeasurement':prior,'note':'旧指示は今回再測定なし。固定候補からの選択に限定。'},ensure_ascii=False,indent=2)+'\n')
(O/'manifest-sha256.json').write_text(json.dumps({str(f.relative_to(O)):hashlib.sha256(f.read_bytes()).hexdigest() for f in O.rglob('*') if f.is_file() and f.name!='manifest-sha256.json'},indent=2)+'\n');print('\n'.join(lines))

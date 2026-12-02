from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
g=read(O/'expected.PRIVATE.json');rows=[];lines=['\nケース別合格数（各方式3回、ウォームアップ除外）']
for k in ['P','Q','R','S']:
 r={'caseId':k,'expected':g[k],'A':[],'B':[]}
 for m in ['A','B']:
  r[m]=[read(O/f'set-{n}'/m/'evaluation.json')['cases'][k] for n in range(1,4)]
 rows.append(r);lines.append(f"{k}: A={sum(e['pass'] for e in r['A'])}/3、B={sum(e['pass'] for e in r['B'])}/3。期待引用={g[k]['expectedQuote']} {g[k]['expectedSpan']}")
 if not all(e['pass'] for e in r['A']):
  lines.append('Aに不合格のあるケースの両方式全結果：'+json.dumps({'A':r['A'],'B':r['B']},ensure_ascii=False))
(O/'case-comparison.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
with (O/'REPORT.txt').open('a') as f:f.write('\n'.join(lines)+'\n全4ケース新規。設計・期待値は生成前に固定し、全32応答の結果を見ても差し替えていない。\n')
(O/'manifest-sha256.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json'},indent=2)+'\n');print('\n'.join(lines))

from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda f:json.loads((O/f).read_text())
rows=read('results.json');pre=read('preflight.json');req=read('requests.json');gold=read('expected.PRIVATE.json')
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
reg=[r for r in rows if pre['groups'][r['variant']]=='regression'];hold=[r for r in rows if pre['groups'][r['variant']]=='holdout'];assert len(reg)==26
rp=sum(r['pass'] for r in reg);assert len(hold)==(8 if rp==26 else 0)
lines=['時間保持指示：既存26条件回帰と条件付き未見4ケース比較','26条件各1回。全件合格時だけ事前固定J1-J4の各版各1回を実行。期待値は採点専用。','比較版=条件付き基準指示+2例+修飾動作の時間保持1文。未見対照は例なしの条件付き基準指示。単一文の効果の比較ではない。','Ollama 0.40.18 / qwen3.5:9b、モデルdigest照合済み。生成設定・Schema固定。直列。','既存回帰 '+str(rp)+'/26']
for r in rows:
 n=r['variant'];assert read(n+'/request.json')==req[n];assert read(n+'/completion.json')['complete'];g=gold[n]
 assert r['pass']==(r['ok'] and r['selection']['selectedQuote']==g['expectedQuote'] and [r['selection']['start'],r['selection']['end']]==g['expectedSpan'])
 lines.append(n+' 期待='+str(g)+' 実際='+str(r.get('selection'))+' 合否='+str(r['pass']))
summary={'regressionPass':rp,'regressionTotal':26,'failed':[r['variant'] for r in reg if not r['pass']],'holdoutExecuted':len(hold)>0}
if hold:
 for mode in ['control','retention']:summary[mode+'Pass']=sum(r['pass'] for r in hold if r['variant'].endswith('-'+mode))
 summary['holdoutTotalPerVersion']=4
 lines.append('未見 対照 '+str(summary['controlPass'])+'/4、比較 '+str(summary['retentionPass'])+'/4')
else:lines.append('回帰不合格のため未見試行は未実行。採用不可。')
lines.extend(['今回各1回の限定結果。反復再現性・未知入力全般の精度は未確認。本体への採用なし。','一時サーバー停止済み。通常設定・本体の変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))

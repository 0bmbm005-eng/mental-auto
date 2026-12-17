from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda f:json.loads((O/f).read_text())
rows=read('results.json');pre=read('preflight.json');req=read('requests.json');gold=read('expected.PRIVATE.json')
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
gate=[r for r in rows if pre['groups'][r['variant']].startswith('gate-')];assert len(gate)==20
passed=all(r['pass'] for r in gate if r['variant'].endswith('-concise'));assert len(rows)==(74 if passed else 20)
summary={'requests':len(rows),'gatePassed':passed,'groups':{},'failed':[]}
lines=['簡潔な選択基準への置換比較','失敗8条件とM/I、計10条件で対照と整理版各1回。比較10/10のときだけ保存済み30条件とE1-E4全候補順24条件を追加。','送信前に全入力・候補順・期待値固定、コードポイント照合済み。選択基準を置換し例2つを除去。それ以外は同一。単一文の効果比較ではない。期待値は採点専用。','Ollama0.40.18/qwen3.5:9b、同一digest・生成設定・Schema。各条件各版1回、直列。']
for r in rows:
 n=r['variant'];assert read(n+'/request.json')==req[n];assert read(n+'/completion.json')['complete'];g=gold[n]
 assert r['pass']==(r['ok'] and r['selection']['selectedQuote']==g['expectedQuote'] and [r['selection']['start'],r['selection']['end']]==g['expectedSpan'])
 group=pre['groups'][n]
 # group already distinguishes control and balanced
 v=summary['groups'].setdefault(group,{'pass':0,'total':0});v['pass']+=int(r['pass']);v['total']+=1
 if not r['pass']:summary['failed'].append(n)
 lines.append(n+' 期待='+str(g)+' 実際='+str(r.get('selection'))+' 合否='+str(r['pass']))
 if not r['ok']:lines.append('検証エラー: '+str(r.get('error'))+' 生の選択応答: '+(O/n/'content.raw.txt').read_text())
summary['eligibleForFurtherValidation']=passed and all(r['pass'] for r in rows if not pre['groups'][r['variant']].startswith('gate-'))
lines.extend(['集計 '+json.dumps(summary,ensure_ascii=False),'比較の改善は今回の固定条件の限定観測。ゲート失敗なら後続検証を省略。回帰失敗なら採用不可。全件合格でも反復・未見全般の精度は未保証で、本体取り込みなし。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))

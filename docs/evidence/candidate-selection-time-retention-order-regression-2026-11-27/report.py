from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda f:json.loads((O/f).read_text())
rows=read('results.json');assert len(rows)==32
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
req=read('requests.json');gold=read('expected.PRIVATE.json');groups={}
lines=['時間保持指示の候補順検証','E1-E4の全6順、M/I/F4/J1の指定順と逆順。32条件各1回。指示・モデル・設定・Schema固定。','開始前のモデル照合スクリプトの古いキー参照による起動失敗あり。推論0件、停止ログはstartup-failed-before-inferenceに保存。修正後の生成は各条件1回のみ。']
for r in rows:
 n=r['variant'];assert read(n+'/request.json')==req[n];assert read(n+'/completion.json')['complete'];g=gold[n]
 assert r['pass']==(r['ok'] and r['selection']['selectedQuote']==g['expectedQuote'] and [r['selection']['start'],r['selection']['end']]==g['expectedSpan'])
 case=n.split('-')[0];v=groups.setdefault(case,{'pass':0,'total':0});v['total']+=1;v['pass']+=int(r['pass'])
 lines.append(n+' 期待='+str(g)+' 実際='+str(r.get('selection'))+' 合否='+str(r['pass']))
summary={'pass':sum(r['pass'] for r in rows),'total':32,'cases':groups,'failed':[r['variant'] for r in rows if not r['pass']]}
lines.extend(['結果 '+str(summary['pass'])+'/32','今回の候補順と各1回の限定結果。反復再現性・未知入力全般は未保証。本体への採用なし。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))

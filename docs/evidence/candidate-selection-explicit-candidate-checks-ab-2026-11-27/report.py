# coding: utf-8
from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda f:json.loads((O/f).read_text())
rows=read('results.json');pre=read('preflight.json');requests=read('requests.json');original=read('original-requests.json');gold=read('expected.PRIVATE.json')
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
sentence='対象名詞に直接かかる修飾節では、その節に含まれる名詞や動詞にかかる時間表現・修飾も含めて全体を選び、対象名詞とは別の名詞出現の修飾は選ばないでください。'
summary={'requests':len(rows),'groups':{},'failed':[]};lines=['候補ごとの明示判定を追加する方式の比較','候補ごとの対象への係り・修飾欠落・主節混入を真偽値で出力した後に引用を選択。出力指示とSchemaを変更。選択基準・入力・候補順・モデル・生成設定固定。期待値は採点専用。','判定の真偽の正しさは自動採点せず、最終引用と範囲を採点。判定配列の候補順・件数・型を検証し、違反は不合格。','8条件各版1回16件。比較8/8時だけ事前固定62条件を各1回。結果後差替え・追加試行なし。']
for row in rows:
 n=row['variant'];r=requests[n];u=json.loads(r['messages'][1]['content']);g=gold[n];assert r['messages'][1:]==original[n]['messages'][1:]
 for f in ['model','options','think','stream']:assert r[f]==original[n][f]
 assert read(n+'/request.json')==r
 if not read(n+'/completion.json')['complete']:assert not row['pass']
 assert row['pass']==(row['ok'] and row['selection']['selectedQuote']==g['expectedQuote'] and [row['selection']['start'],row['selection']['end']]==g['expectedSpan'])
 group=pre['groups'][n];v=summary['groups'].setdefault(group,{'pass':0,'total':0});v['pass']+=int(row['pass']);v['total']+=1
 if not row['pass']:summary['failed'].append(n)
 if r['format']['properties'].get('candidateChecks'):
  lines.append('判定を含む生応答 '+(O/n/'response.raw.json').read_text())
 lines.append(n+' 原文='+u['quote']+' 期待='+str(g)+' 実際='+str(row.get('selection'))+' 合否='+str(row['pass']))
 if not row['ok']:lines.append('生応答 '+(O/n/'content.raw.txt').read_text())
gate=[r for r in rows if pre['groups'][r['variant']]=='gate-checks'];assert len(gate)==8;passed=all(r['pass'] for r in gate);summary['gatePassed']=passed
val=[r for r in rows if pre['groups'][r['variant']]=='validation'];assert len(val)==(62 if passed else 0)
summary['eligibleForFurtherValidation']=passed and all(r['pass'] for r in val)
lines.extend(['集計 '+json.dumps(summary,ensure_ascii=False),'各条件1回の限定結果。未知入力全般・並行・反復精度は未保証。不合格の版は採用しない。全件合格でも本体取り込みなし。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n');print(json.dumps(summary,ensure_ascii=False,indent=2))

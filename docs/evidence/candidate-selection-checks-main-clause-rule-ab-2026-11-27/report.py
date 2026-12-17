# coding: utf-8
from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda f:json.loads((O/f).read_text())
rows=read('results.json');pre=read('preflight.json');requests=read('requests.json');original=read('original-requests.json');gold=read('expected.PRIVATE.json')
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
sentence='主節の動作の時点や文全体の接続を示す語句を含む候補はincludesMainClause=trueとして除外し、その語句だけを除いたことを理由にomitsModifier=trueにしないでください。'
summary={'requests':len(rows),'groups':{},'failed':[]};lines=['主節混入と修飾欠落の判定を明確にする1文の比較','候補別明示判定版に1文だけ追加。入力・候補順・モデル・生成設定・判定Schema固定。期待値は採点専用。',sentence,'8条件各版1回16件。比較8/8時だけ事前固定62条件を各1回。結果後差替え・追加試行なし。']
for row in rows:
 n=row['variant'];r=requests[n];u=json.loads(r['messages'][1]['content']);g=gold[n];q=json.loads(json.dumps(r));q['messages'][0]['content']=q['messages'][0]['content'].replace(sentence,'');assert q==original[n]
 assert read(n+'/request.json')==r
 if not read(n+'/completion.json')['complete']:assert not row['pass']
 assert row['pass']==(row['ok'] and row['selection']['selectedQuote']==g['expectedQuote'] and [row['selection']['start'],row['selection']['end']]==g['expectedSpan'])
 group=pre['groups'][n];v=summary['groups'].setdefault(group,{'pass':0,'total':0});v['pass']+=int(row['pass']);v['total']+=1
 if not row['pass']:summary['failed'].append(n)
 lines.append('判定を含む生応答 '+(O/n/'response.raw.json').read_text())
 lines.append(n+' 原文='+u['quote']+' 期待='+str(g)+' 実際='+str(row.get('selection'))+' 合否='+str(row['pass']))
 if not row['ok']:lines.append('生応答 '+(O/n/'content.raw.txt').read_text())
gate=[r for r in rows if pre['groups'][r['variant']]=='gate-binding'];assert len(gate)==8;passed=all(r['pass'] for r in gate);summary['gatePassed']=passed
val=[r for r in rows if pre['groups'][r['variant']]=='validation'];assert len(val)==(62 if passed else 0)
summary['eligibleForFurtherValidation']=passed and all(r['pass'] for r in val)
lines.extend(['集計 '+json.dumps(summary,ensure_ascii=False),'各条件1回の限定結果。未知入力全般・並行・反復精度は未保証。不合格の版は採用しない。全件合格でも本体取り込みなし。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n');print(json.dumps(summary,ensure_ascii=False,indent=2))

# coding: utf-8
from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda f:json.loads((O/f).read_text())
rows=read('results.json');pre=read('preflight.json');requests=read('requests.json');original=read('original-requests.json');gold=read('expected.PRIVATE.json')
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
sentence='対象名詞に直接かかる修飾節では、その節に含まれる名詞や動詞にかかる時間表現・修飾も含めて全体を選び、対象名詞とは別の名詞出現の修飾は選ばないでください。'
summary={'requests':len(rows),'groups':{},'failed':[]};lines=['候補範囲メタデータだけを追加する比較','直前の修飾連鎖1文版を対照。比較版はcandidateSpans配列をuserに追加しただけ。全候補をコードポイントで一意照合。期待値不使用で範囲算出。指示・候補順・原文・モデル・設定・Schema固定。','追加フィールド=candidateSpans（quote/start/end）','8条件各版1回16件。比較8/8時だけ事前固定62条件を各1回。結果後差替え・追加試行なし。']
for row in rows:
 n=row['variant'];r=requests[n];u=json.loads(r['messages'][1]['content']);g=gold[n];q=json.loads(json.dumps(r));u0=json.loads(original[n]['messages'][1]['content']);v=json.loads(q['messages'][1]['content']);spans=v.pop('candidateSpans',None);assert v==u0
 if spans is not None:
  assert [p['quote'] for p in spans]==u0['candidateQuotes']
  for p in spans:assert u0['quote'].count(p['quote'])==1 and u0['quote'][p['start']:p['end']]==p['quote'] and p['start']==u0['quote'].index(p['quote'])
 q['messages'][1]['content']=original[n]['messages'][1]['content'];assert q==original[n]
 assert read(n+'/request.json')==r and read(n+'/completion.json')['complete']
 assert row['pass']==(row['ok'] and row['selection']['selectedQuote']==g['expectedQuote'] and [row['selection']['start'],row['selection']['end']]==g['expectedSpan'])
 group=pre['groups'][n];v=summary['groups'].setdefault(group,{'pass':0,'total':0});v['pass']+=int(row['pass']);v['total']+=1
 if not row['pass']:summary['failed'].append(n)
 lines.append(n+' 原文='+u['quote']+' 期待='+str(g)+' 実際='+str(row.get('selection'))+' 合否='+str(row['pass']))
 if not row['ok']:lines.append('生応答 '+(O/n/'content.raw.txt').read_text())
gate=[r for r in rows if pre['groups'][r['variant']]=='gate-metadata'];assert len(gate)==8;passed=all(r['pass'] for r in gate);summary['gatePassed']=passed
val=[r for r in rows if pre['groups'][r['variant']]=='validation'];assert len(val)==(62 if passed else 0)
summary['eligibleForFurtherValidation']=passed and all(r['pass'] for r in val)
lines.extend(['集計 '+json.dumps(summary,ensure_ascii=False),'各条件1回の限定結果。未知入力全般・並行・反復精度は未保証。不合格の版は採用しない。全件合格でも本体取り込みなし。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n');print(json.dumps(summary,ensure_ascii=False,indent=2))

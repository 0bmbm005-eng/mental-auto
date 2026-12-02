# coding: utf-8
from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda f:json.loads((O/f).read_text())
rows=read('results.json');pre=read('preflight.json');requests=read('requests.json');gold=read('expected.PRIVATE.json')
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
cleanup=read('cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualServerAvailable'] and cleanup['usualVersionUnchanged']
summary={'requests':len(rows),'groups':{},'failed':[]};lines=['候補列挙Schemaの対照比較','selectedQuoteのenumに全送信候補を順序どおり列挙。formatとsystem埋込Schemaを同期。選択基準・原文・候補・モデル・設定は固定。正解は採点専用。','位置除外後の候補を使う別方式の評価。元の候補集合を変更しない方式とは区別。','N1全6順各版1回12件。enum6/6時のみ保存済み30+候補順20。全50件合格時のみ事前固定O1-O4各版1回。最大70件。','Ollama0.40.18/qwen3.5:9b、同一digest/temperature0/seed42/num_predict512/think=false/stream=false、直列。']
for row in rows:
 n=row['variant'];r=requests[n];u=json.loads(r['messages'][1]['content']);g=gold[n];group=pre['groups'][n]
 assert read(n+'/request.json')==r and read(n+'/completion.json')['complete']
 if group.endswith('-enum') or group in ['regression','orders']:
  assert r['format']['properties']['selectedQuote']['enum']==u['candidateQuotes']
  embedded=r['messages'][0]['content'].split(chr(10)+'出力JSON Schema:'+chr(10))[1];assert json.loads(embedded)==r['format']
 raw=json.loads((O/n/'content.raw.txt').read_text());inside=raw.get('selectedQuote') in u['candidateQuotes']
 summary.setdefault('candidateMembership',{}).setdefault(group,{'inside':0,'outside':0})['inside' if inside else 'outside']+=1
 assert row['pass']==(row['ok'] and row['selection']['selectedQuote']==g['expectedQuote'] and [row['selection']['start'],row['selection']['end']]==g['expectedSpan'])
 if n.endswith('-enum'):
  assert r['format']['properties']['selectedQuote']['enum']==u['candidateQuotes']
  s=r['messages'][0]['content'];marker=chr(10)+'出力JSON Schema:'+chr(10);assert json.loads(s.split(marker)[1])==r['format']
  if group.startswith(('gate-','holdout-')):
   control=requests[n[:-4]+'control'];c=json.loads(json.dumps(r));c['format']['properties']['selectedQuote'].pop('enum');c['messages'][0]['content']=control['messages'][0]['content'];assert c==control
 try:value=json.loads((O/n/'content.raw.txt').read_text());member=isinstance(value,dict) and value.get('selectedQuote') in u['candidateQuotes']
 except Exception:member=False
 counts=summary['groups'].setdefault(group,{'pass':0,'total':0,'candidateMembershipPass':0});counts['pass']+=int(row['pass']);counts['total']+=1;counts['candidateMembershipPass']+=int(member)
 if not row['pass']:summary['failed'].append(n)
 lines.append(n+' 期待='+str(g)+' 実際='+str(row.get('selection'))+' 候補内='+str(member)+' 合否='+str(row['pass']))
 if not row['ok']:lines.append('生応答 '+(O/n/'content.raw.txt').read_text())
gate=[r for r in rows if pre['groups'][r['variant']]=='gate-enum'];assert len(gate)==6;passed=all(r['pass'] for r in gate);summary['gatePassed']=passed
validation=[r for r in rows if pre['groups'][r['variant']] in ['regression','orders']];assert len(validation)==(50 if passed else 0)
hold=[r for r in rows if pre['groups'][r['variant']].startswith('holdout-')];vp=passed and all(r['pass'] for r in validation);assert len(hold)==(8 if vp else 0)
summary['eligibleForFurtherValidation']=vp and all(r['pass'] for r in hold if pre['groups'][r['variant']]=='holdout-enum')
lines.extend(['集計 '+json.dumps(summary,ensure_ascii=False),'候補内に出力を制限できても意味上の正解選択とは別。各条件各版1回の限定評価。反復・未知入力全般・並行精度は未保証。本体取り込みなし。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))

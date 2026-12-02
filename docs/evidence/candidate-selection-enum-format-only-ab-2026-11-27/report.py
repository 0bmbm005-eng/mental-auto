# coding: utf-8
from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda f:json.loads((O/f).read_text())
rows=read('results.json');pre=read('preflight.json');requests=read('requests.json');gold=read('expected.PRIVATE.json')
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
cleanup=read('cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualServerAvailable'] and cleanup['usualVersionUnchanged']
summary={'requests':len(rows),'groups':{},'failed':[]};lines=['指示内Schemaの影響を分離する比較','API format Schemaのenumは同一。比較版systemを列挙前の保存内容に戻した。選択基準・入力・候補・モデル・生成設定は固定。正解は採点専用。','指示内SchemaはAPI Schemaと矛盾しない上位制約。候補集合は位置除外後のもの。元候補集合をそのまま使う方式の評価ではない。','8条件各版1回16件。比較8/8時のみ30回帰+20候補順。全50件合格時のみ事前固定O1-O4各版1回。最大74件。','Ollama0.40.18/qwen3.5:9b、同一digest/temperature0/seed42/num_predict512/think=false/stream=false、直列。']
marker=chr(10)+'出力JSON Schema:'+chr(10)
for row in rows:
 n=row['variant'];r=requests[n];u=json.loads(r['messages'][1]['content']);g=gold[n];group=pre['groups'][n]
 assert read(n+'/request.json')==r and read(n+'/completion.json')['complete'];assert r['format']['properties']['selectedQuote']['enum']==u['candidateQuotes']
 embedded=json.loads(r['messages'][0]['content'].split(marker)[1]);s=json.loads(json.dumps(r['format']))
 if n.endswith('-formatonly'):s['properties']['selectedQuote'].pop('enum')
 assert embedded==s
 if n.endswith('-formatonly') and group.startswith(('gate-','holdout-')):
  control=requests[n.rsplit('-',1)[0]+'-control'];q=json.loads(json.dumps(r));q['messages'][0]['content']=control['messages'][0]['content'];assert q==control
 try:raw=json.loads((O/n/'content.raw.txt').read_text());member=isinstance(raw,dict) and raw.get('selectedQuote') in u['candidateQuotes']
 except Exception:member=False
 assert row['pass']==(row['ok'] and row['selection']['selectedQuote']==g['expectedQuote'] and [row['selection']['start'],row['selection']['end']]==g['expectedSpan'])
 counts=summary['groups'].setdefault(group,{'pass':0,'total':0,'candidateMembershipPass':0});counts['pass']+=int(row['pass']);counts['total']+=1;counts['candidateMembershipPass']+=int(member)
 if not row['pass']:summary['failed'].append(n)
 lines.append(n+' 原文='+u['quote']+' 期待='+str(g)+' 実際='+str(row.get('selection'))+' 候補内='+str(member)+' 合否='+str(row['pass']))
 if not row['ok']:lines.append('生応答 '+(O/n/'content.raw.txt').read_text())
gate=[r for r in rows if pre['groups'][r['variant']]=='gate-formatonly'];assert len(gate)==8;passed=all(r['pass'] for r in gate);summary['gatePassed']=passed
validation=[r for r in rows if pre['groups'][r['variant']] in ['regression','orders']];assert len(validation)==(50 if passed else 0)
hold=[r for r in rows if pre['groups'][r['variant']].startswith('holdout-')];vp=passed and all(r['pass'] for r in validation);assert len(hold)==(8 if vp else 0)
summary['eligibleForFurtherValidation']=vp and all(r['pass'] for r in hold if pre['groups'][r['variant']]=='holdout-formatonly')
lines.extend(['集計 '+json.dumps(summary,ensure_ascii=False),'各条件各版1回の限定評価。候補内出力と意味上の正解は別。反復・未知入力全般・並行精度は未保証。本体取り込みなし。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))

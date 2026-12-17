# coding: utf-8
from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda f:json.loads((O/f).read_text())
rows=read('results.json');pre=read('preflight.json');requests=read('requests.json');gold=read('expected.PRIVATE.json')
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
cleanup=read('cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualServerAvailable'] and cleanup['usualVersionUnchanged']
summary={'requests':len(rows),'groups':{},'failed':[]};lines=['候補番号出力の対照比較','対照は引用文字列、比較は1始まり候補番号。選択基準・原文・候補順・モデル・設定固定。出力契約とSchemaを変更。','番号から引用への写像は事前固定し期待値を使わない。生応答を保存し誤番号や不正型は補正しない。位置除外後の候補を使う方式の評価。','8条件各版1回16件。比較8/8時のみ30回帰+20候補順。全50件合格時のみ固定O1-O4各版1回。最大74件。','Ollama0.40.18/qwen3.5:9b、同一digest/temperature0/seed42/num_predict512/think=false/stream=false、直列。']
marker=chr(10)+'出力JSON Schema:'+chr(10)
for row in rows:
 n=row['variant'];r=requests[n];u=json.loads(r['messages'][1]['content']);g=gold[n];group=pre['groups'][n]
 assert read(n+'/request.json')==r and read(n+'/completion.json')['complete']
 raw=json.loads((O/n/'content.raw.txt').read_text());isIndex='candidateIndex' in r['format']['properties']
 if isIndex:
  assert r['format']['properties']['candidateIndex']['enum']==list(range(1,len(u['candidateQuotes'])+1));assert json.loads(r['messages'][0]['content'].split(marker)[1])==r['format']
  ix=raw.get('candidateIndex');member=type(ix)==int and 1<=ix<=len(u['candidateQuotes']);mapped=u['candidateQuotes'][ix-1] if member else None
  if row['ok']:assert row['selection']['selectedQuote']==mapped
  if group.startswith(('gate-','holdout-')):
   control=requests[n.rsplit('-',1)[0]+'-control'];assert r['messages'][1:]==control['messages'][1:]
   for field in ['model','options','think','stream']:assert r[field]==control[field]
   before=control['messages'][0]['content'].split(marker)[0];after=r['messages'][0]['content'].split(marker)[0];assert after==before.replace('対象のmentionIdと候補文字列をそのままselectedQuoteとしてSchemaに従うJSONで返してください。','対象のmentionIdと、candidateQuotesの先頭を1とする候補番号をcandidateIndexとしてSchemaに従うJSONで返してください。')
 else:mapped=raw.get('selectedQuote');member=mapped in u['candidateQuotes']
 assert row['pass']==(row['ok'] and row['selection']['selectedQuote']==g['expectedQuote'] and [row['selection']['start'],row['selection']['end']]==g['expectedSpan'])
 counts=summary['groups'].setdefault(group,{'pass':0,'total':0,'validCandidate':0});counts['pass']+=int(row['pass']);counts['total']+=1;counts['validCandidate']+=int(member)
 if not row['pass']:summary['failed'].append(n)
 lines.append(n+' 原文='+u['quote']+' 期待='+str(g)+' 生の選択='+str(raw)+' 対応引用='+str(mapped)+' 実際='+str(row.get('selection'))+' 合否='+str(row['pass']))
gate=[r for r in rows if pre['groups'][r['variant']]=='gate-index'];assert len(gate)==8;passed=all(r['pass'] for r in gate);summary['gatePassed']=passed
validation=[r for r in rows if pre['groups'][r['variant']] in ['regression','orders']];assert len(validation)==(50 if passed else 0)
hold=[r for r in rows if pre['groups'][r['variant']].startswith('holdout-')];vp=passed and all(r['pass'] for r in validation);assert len(hold)==(8 if vp else 0)
summary['eligibleForFurtherValidation']=vp and all(r['pass'] for r in hold if pre['groups'][r['variant']]=='holdout-index')
lines.extend(['集計 '+json.dumps(summary,ensure_ascii=False),'各条件各版1回の限定評価。番号出力の適合と意味上の正解は別。反復・未知入力全般・並行精度は未保証。本体取り込みなし。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))

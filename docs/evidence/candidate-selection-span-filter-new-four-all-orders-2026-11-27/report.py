# coding: utf-8
from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda f:json.loads((O/f).read_text())
rows=read('results.json');assert len(rows)==40
pre=read('preflight.json');requests=read('requests.json');original=read('original-requests.json');gold=read('expected.PRIVATE.json');maps=read('filter-mappings.json')
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
cleanup=read('cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualServerAvailable'] and cleanup['usualVersionUnchanged']
summary={'requests':40,'groups':{},'cases':{},'failed':[]}
lines=['新規4ケースの除外後全候補順比較','N1/N2/N4各6順、N3各2順、計20順×2方式=40件。各1回、指示固定。',(O/'SCOPE.txt').read_text(),'評価範囲','除外対象候補の元位置を固定し保持候補を全順で入れ替えた。元の4候補全24順ではない。入力・候補順・期待値は送信前固定。正解は採点専用。','Ollama0.40.18/qwen3.5:9b、同一digest・生成設定・Schema。全32件直列。候補集合を変える別方式の比較。本体取り込みなし。']
for row in rows:
 n=row['variant'];r=requests[n];u=json.loads(r['messages'][1]['content']);v=json.loads(original[n]['messages'][1]['content']);g=gold[n];assert read(n+'/request.json')==r;assert read(n+'/completion.json')['complete']
 assert row['pass']==(row['ok'] and row['selection']['selectedQuote']==g['expectedQuote'] and [row['selection']['start'],row['selection']['end']]==g['expectedSpan'])
 for f in ['model','options','format','think','stream']:assert r[f]==original[n][f]
 assert r['messages'][0]==original[n]['messages'][0]
 copy=dict(u);copy['candidateQuotes']=v['candidateQuotes'];assert copy==v
 if n.endswith('-filtered'):
  target=next(m for m in v['nounMentions'] if m['mentionId']==v['selectionTargetId']);keep=[]
  for c in v['candidateQuotes']:
   assert v['quote'].count(c)==1;s=v['quote'].index(c);e=s+len(c)
   if not(s<target['end'] and e>target['start']):keep.append(c)
  assert keep==u['candidateQuotes']
 group=pre['groups'][n];counts=summary['groups'].setdefault(group,{'pass':0,'total':0});counts['pass']+=int(row['pass']);counts['total']+=1
 case=n.split('-')[0];mode=n.rsplit('-',1)[-1];counts=summary['cases'].setdefault(case+'-'+mode,{'pass':0,'total':0});counts['pass']+=int(row['pass']);counts['total']+=1
 if not row['pass']:summary['failed'].append(n)
 lines.append(n+' 原文='+u['quote']+' 期待='+str(g)+' 実際='+str(row.get('selection'))+' 合否='+str(row['pass']))
 if not row['ok']:lines.append('生応答 '+(O/n/'content.raw.txt').read_text())
summary['eligibleForFurtherValidation']=all(r['pass'] for r in rows if r['variant'].endswith('-filtered'))
lines.extend(['集計 '+json.dumps(summary,ensure_ascii=False),'全件合格でも各1回の限定結果。元K3の原因は判定保留。元K3の不合格や期待値は変更しない。未知入力全般・反復・並行処理の精度は未保証。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))

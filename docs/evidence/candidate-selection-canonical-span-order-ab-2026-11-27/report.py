# coding: utf-8
from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda f:json.loads((O/f).read_text())
rows=read('results.json');pre=read('preflight.json');requests=read('requests.json');original=read('original-requests.json');gold=read('expected.PRIVATE.json')
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
cleanup=read('cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualServerAvailable'] and cleanup['usualVersionUnchanged']
summary={'requests':len(rows),'groups':{},'failed':[]};lines=['原文位置による候補順統一の比較','原文開始位置昇順、同位置なら終了位置昇順。正解や文意を使わず候補順とAPI enum順を同期。候補集合・指示・モデル・生成設定・Schema制約内容は固定。','位置情報候補除外とAPI enum済みの方式上で比較。候補順を変更する別方式の評価。','8条件各版1回16件。比較8/8時のみ30回帰+20入力順、全50件合格時のみ固定O1-O4各版1回8件。最大74件。','Ollama0.40.18/qwen3.5:9b、同一digest/temperature0/seed42/num_predict512/think=false/stream=false、直列。']
for row in rows:
 n=row['variant'];r=requests[n];o=original[n];u=json.loads(r['messages'][1]['content']);v=json.loads(o['messages'][1]['content']);g=gold[n];group=pre['groups'][n]
 assert read(n+'/request.json')==r and read(n+'/completion.json')['complete'];assert sorted(u['candidateQuotes'])==sorted(v['candidateQuotes']);q=dict(u);q['candidateQuotes']=v['candidateQuotes'];assert q==v
 q=json.loads(json.dumps(r));q['messages'][1]['content']=o['messages'][1]['content'];q['format']['properties']['selectedQuote']['enum']=o['format']['properties']['selectedQuote']['enum'];assert q==o
 assert r['format']['properties']['selectedQuote']['enum']==u['candidateQuotes']
 if n.endswith('-canonical'):assert u['candidateQuotes']==sorted(v['candidateQuotes'],key=lambda c:(v['quote'].index(c),v['quote'].index(c)+len(c)))
 try:raw=json.loads((O/n/'content.raw.txt').read_text());member=isinstance(raw,dict) and raw.get('selectedQuote') in u['candidateQuotes']
 except Exception:member=False
 assert row['pass']==(row['ok'] and row['selection']['selectedQuote']==g['expectedQuote'] and [row['selection']['start'],row['selection']['end']]==g['expectedSpan'])
 counts=summary['groups'].setdefault(group,{'pass':0,'total':0,'candidateMembershipPass':0});counts['pass']+=int(row['pass']);counts['total']+=1;counts['candidateMembershipPass']+=int(member)
 if not row['pass']:summary['failed'].append(n)
 lines.append(n+' 原文='+u['quote']+' 送信候補='+str(u['candidateQuotes'])+' 期待='+str(g)+' 実際='+str(row.get('selection'))+' 合否='+str(row['pass']))
 if not row['ok']:lines.append('生応答 '+(O/n/'content.raw.txt').read_text())
gate=[r for r in rows if pre['groups'][r['variant']]=='gate-canonical'];assert len(gate)==8;passed=all(r['pass'] for r in gate);summary['gatePassed']=passed
validation=[r for r in rows if pre['groups'][r['variant']] in ['regression','orders']];assert len(validation)==(50 if passed else 0)
hold=[r for r in rows if pre['groups'][r['variant']].startswith('holdout-')];vp=passed and all(r['pass'] for r in validation);assert len(hold)==(8 if vp else 0)
summary['eligibleForFurtherValidation']=vp and all(r['pass'] for r in hold if pre['groups'][r['variant']]=='holdout-canonical')
summary['uniqueOrderRequests']=len({json.dumps(requests[r['variant']],sort_keys=True,ensure_ascii=False) for r in rows if pre['groups'][r['variant']]=='orders'})
lines.extend(['集計 '+json.dumps(summary,ensure_ascii=False),'統一後同一入力になる条件は独立な候補順の精度とは数えない。各1回の限定評価。反復・未知入力全般・並行精度は未保証。本体取り込みなし。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n');print(json.dumps(summary,ensure_ascii=False,indent=2))

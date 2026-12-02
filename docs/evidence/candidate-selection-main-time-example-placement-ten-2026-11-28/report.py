# coding: utf-8
import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');qs=load('requests.json');fs=load('fallback-requests.json');gold=load('expected.PRIVATE.json');c=load('cleanup.json');assert len(r)==30 and c['temporaryPortClosed'] and c['usualVersionUnchanged']
for f,h in load('frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h
for diff in load('diff-check.json'):
 case=diff['caseId'];example=diff['addedExample']
 for arm in ['control','early','late']:
  for data in [qs,fs]:
   q=copy.deepcopy(data[case+'-'+arm]);base=data[case+'-control']
   if arm!='control':assert q['messages'][0]['content'].count(example)==1;q['messages'][0]['content']=q['messages'][0]['content'].replace(example,'')
   assert q==base
  q=copy.deepcopy(fs[case+'-'+arm]);q['format']['properties']['rankedQuotes'].pop('enum');assert q==qs[case+'-'+arm]
by={arm:{x['caseId']:x for x in r if x['variant'].endswith('-'+arm)} for arm in ['control','early','late']};s={'logicalProcesses':30,'casesPerArm':10,'httpRequests':sum(x['requestsSent'] for x in r),'arms':{},'adopted':False}
for arm in by:
 rows=by[arm];a=by['control'];s['arms'][arm]={'pass':sum(x['pass'] for x in rows.values()),'total':10,'httpRequests':sum(x['requestsSent'] for x in rows.values()),'fallbackCases':[k for k,x in rows.items() if x['usedFallback']],'improved':[k for k in a if not a[k]['pass'] and rows[k]['pass']],'regressed':[k for k in a if a[k]['pass'] and not rows[k]['pass']]}
s['eligibleArms']=[arm for arm in ['late','early'] if s['arms'][arm]['pass']==10 and not s['arms'][arm]['regressed']];s['selectedForNextValidation']=s['eligibleArms'][0] if s['eligibleArms'] else None
lines=['主動作時間を外す例文の追加位置比較：固定10件x3条件、各1処理。JST 2026-11-28。',json.dumps(s,ensure_ascii=False),'control追加なし、early既存例文の前、late既存例文の後。第1段と形式不正時の固定第2段の両方へ同じ例を挿入。候補/順/原文/他の指示/Schema/モデル/生成設定/処理は固定。期待値は採点専用。追加位置の事前指定どおりで、結果を見た修正なし。']
for x in r:
 key=x['variant'];z=x.get('selection');g=gold[key];score=bool(x['ok'] and z and z['selectedQuote']==g['expectedQuote'] and [z['start'],z['end']]==g['expectedSpan']);assert x['pass']==score;selection=f"{z['selectedQuote']} [{z['start']},{z['end']}) 元候補{z['rank']}位" if z else '選択未成立: '+x.get('error','unknown');lines.append(f"{key}: {selection} / {'合格' if score else '不合格'} / HTTP {x['requestsSent']}回 / 第2段={x['usedFallback']}")
lines+=['10/10かつ退行なしのみ次の43件へ。複数通過なら事前優先late/earlyで選ぶ。既知失敗を参照した探索的設計で一般精度の証明ではない。','一時サーバー停止済み。本体/通常設定/commit/push変更なし。保存応答補正、意味正誤に基づく追加送信なし。'];(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))

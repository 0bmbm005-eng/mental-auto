# coding: utf-8
import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');qs=load('requests.json');gold=load('expected.PRIVATE.json');cleanup=load('cleanup.json');assert len(r)==32 and cleanup['temporaryPortClosed'] and cleanup['usualVersionUnchanged']
for f,h in load('frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h
arms=['control','metadata','instruction','both'];by={arm:{x['caseId']:x for x in r if x['variant'].endswith('-'+arm)} for arm in arms}
for diff in load('diff-check.json'):
 case=diff['caseId'];base=qs[case+'-control'];original=json.loads(base['messages'][1]['content'])
 for arm in arms:
  q=copy.deepcopy(qs[case+'-'+arm]);d=json.loads(q['messages'][1]['content'])
  if arm in ['instruction','both']:
   s=diff['instruction'];assert q['messages'][0]['content'].startswith(s);q['messages'][0]['content']=q['messages'][0]['content'][len(s):]
  if arm in ['metadata','both']:
   spans=d.pop('candidateSpans');assert spans==diff['metadata']
   for span in spans:assert original['quote'][span['start']:span['end']]==span['quote']
   assert d==original;q['messages'][1]['content']=base['messages'][1]['content']
  assert q==base
summary={'requests':32,'perCondition':8,'conditions':{},'adopted':False}
for arm in arms:
 a=by['control'];v=by[arm];summary['conditions'][arm]={'pass':sum(x['pass'] for x in v.values()),'total':8,'improved':[k for k in a if not a[k]['pass'] and v[k]['pass']],'regressed':[k for k in a if a[k]['pass'] and not v[k]['pass']]}
summary['eligibleForCommon43']=summary['conditions']['both']['pass']==8 and not summary['conditions']['both']['regressed']
lines=['候補位置情報と位置一致指示の2x2比較。固定8件・各条件1回・計32回。JST 2026-11-28。',json.dumps(summary,ensure_ascii=False),'control=元のまま、metadata=candidateSpansのみ追加、instruction=位置一致1文のみ追加、both=両方。位置情報は原文から機械算出、期待値は採点のみ。原文/候補順/他の指示/Schema/モデル/生成設定固定。候補の削除なし。']
for x in r:
 z=x.get('selection');g=gold[x['variant']];c=load(x['variant']+'/completion.json');score=bool(c['complete'] and x['ok'] and z and z['selectedQuote']==g['expectedQuote'] and [z['start'],z['end']]==g['expectedSpan']);assert x['pass']==score
 d=json.loads(qs[x['variant']]['messages'][1]['content']);target=next(m for m in d['nounMentions'] if m['mentionId']==d['selectionTargetId']);endMatch=bool(z and z['end']==target['start']);selection=f"{z['selectedQuote']} [{z['start']},{z['end']}) 候補{z['rank']}位" if z else '選択未成立: '+x.get('error','unknown');lines.append(f"{x['variant']}: {selection} / {'合格' if score else '不合格'} / 対象名詞開始との末尾一致={endMatch} / complete={c['complete']}")
lines+=['末尾一致は補助観測であり、必要な時間表現や範囲の完全一致を満たさなければ不合格。既知8件の探索的比較で一般精度の証明ではない。過去の別系列は今回の集計に混ぜない。','bothが8/8かつ退行なしのときだけ共通43件へ進む。再試行・補正なし。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'];(p/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))

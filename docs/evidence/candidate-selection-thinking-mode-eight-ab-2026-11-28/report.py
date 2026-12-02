# coding: utf-8
import pathlib,json,copy,hashlib,statistics
p=pathlib.Path(__file__).resolve().parent
load=lambda f:json.loads((p/f).read_text())
r=load('results.json');qs=load('requests.json');g=load('expected.PRIVATE.json');c=load('cleanup.json')
assert len(r)==16 and c['temporaryPortClosed'] and c['usualVersionUnchanged']
for f,h in load('frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h
for k,q in qs.items():
 if k.endswith('-thinking'):
  a=copy.deepcopy(q);assert a.pop('think') is True;b=copy.deepcopy(qs[k.replace('-thinking','-control')]);assert b.pop('think') is False;assert a==b and a['options']['num_predict']==2048
s={'casesPerCondition':8,'budgetBoth':2048,'onlyDifference':'think','adopted':False,'arms':{}}
lines=['推論モード比較：固定8件、各条件1回、計16回。JST 2026-11-28。','両条件ともnum_predict=2048。差分はthink false/trueのみ。過去の512上限と別実験。期待値は採点のみ。再試行・応答補正なし。']
for arm in ['control','thinking']:
 rows=[x for x in r if x['variant'].endswith('-'+arm)]
 s['arms'][arm]={'pass':sum(bool(x['pass']) for x in rows),'total':8,'wallTotalSeconds':sum(x['wallSeconds'] for x in rows),'perRequestMedianSeconds':statistics.median(x['wallSeconds'] for x in rows),'complete':0,'reasoningFieldPresent':0}
 for x in rows:
  k=x['variant'];raw=load(k+'/response.raw.json');completion=load(k+'/completion.json');meta={'done':raw.get('done'),'doneReason':raw.get('done_reason'),'promptTokens':raw.get('prompt_eval_count'),'generatedTokens':raw.get('eval_count'),'thinkingPresent':bool(raw.get('message',{}).get('thinking')),'thinkingCharacters':len(raw.get('message',{}).get('thinking','')),'answerCharacters':len(raw.get('message',{}).get('content',''))}
  (p/k/'response-metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n');s['arms'][arm]['complete']+=int(completion['complete']);s['arms'][arm]['reasoningFieldPresent']+=int(meta['thinkingPresent'])
  z=x.get('selection');e=g[k];score=bool(completion['complete'] and x.get('ok') and z and z['selectedQuote']==e['expectedQuote'] and [z['start'],z['end']]==e['expectedSpan']);assert x['pass']==score
  selection=f"{z['selectedQuote']} [{z['start']},{z['end']}) 候補{z['rank']}位" if z else '選択未成立: '+x.get('error','unknown')
  lines.append(f"{k}: {selection} / {'合格' if score else '不合格'} / {x['wallSeconds']:.3f}秒 / generatedTokens={meta['generatedTokens']}, doneReason={meta['doneReason']}, thinkingPresent={meta['thinkingPresent']}")
a={x['caseId']:x for x in r if x['variant'].endswith('-control')};b={x['caseId']:x for x in r if x['variant'].endswith('-thinking')}
s['improved']=[k for k in a if not a[k]['pass'] and b[k]['pass']];s['regressed']=[k for k in a if a[k]['pass'] and not b[k]['pass']]
s['eligibleForCommon43']=s['arms']['thinking']['pass']==8 and not s['regressed']
lines.insert(2,json.dumps(s,ensure_ascii=False))
lines+=['出力打切りを不合格として含める。思考内容は解析・引用せず、有無と長さだけを記録。ウォームアップを分離していない各1回の値であり、時間は参考値。','2048上限で打切りがあれば、推論モード自体の精度評価と区別する。8/8かつ退行なしを満たさなければ43件へ進めず、採用しない。','一時サーバー停止・通常サーバー維持をcleanup.jsonで確認。本体変更、commit、pushなし。']
(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n')
(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n')
print('\n'.join(lines))

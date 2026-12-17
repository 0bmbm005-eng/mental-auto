import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');qs=load('requests.json');gold=load('expected.PRIVATE.json');cleanup=load('cleanup.json');assert len(r)==16 and cleanup['temporaryPortClosed'] and cleanup['usualVersionUnchanged']
for f,h in load('frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h
example=load('example-validation.json')['passage']
for key,q in qs.items():
 if not key.endswith('-example'):continue
 a=copy.deepcopy(q);s=a['messages'][0]['content'];assert s.count(example)==1;a['messages'][0]['content']=s.replace(example,'');assert a==qs[key.replace('-example','-control')]
by={arm:{x['caseId']:x for x in r if x['variant'].endswith('-'+arm)} for arm in ['control','example']};a=by['control'];b=by['example'];s={'casesPerCondition':8,'controlPass':sum(x['pass'] for x in a.values()),'examplePass':sum(x['pass'] for x in b.values()),'improved':[k for k in a if not a[k]['pass'] and b[k]['pass']],'regressed':[k for k in a if a[k]['pass'] and not b[k]['pass']],'adopted':False};s['eligibleForCommon43']=s['examplePass']==8 and not s['regressed']
lines=['同名詞の別出現を区別する例文追加：固定8件、各条件1回、計16回。JST 2026-11-28。',json.dumps(s,ensure_ascii=False),'差分は候補順の指示の直前に例文1段落を追加しただけ。対象2つ目の靴を扱う別文を使用。既知失敗の構造に合わせた探索的設計であり未知精度の証明ではない。原文/候補順/既存指示/Schema/モデル/設定固定。期待値は採点のみ。']
for x in r:
 z=x.get('selection');e=gold[x['variant']];c=load(x['variant']+'/completion.json');score=bool(c['complete'] and x['ok'] and z and z['selectedQuote']==e['expectedQuote'] and [z['start'],z['end']]==e['expectedSpan']);assert x['pass']==score
 selection=f"{z['selectedQuote']} [{z['start']},{z['end']}) 候補{z['rank']}位" if z else '選択未成立: '+x.get('error','unknown');lines.append(f"{x['variant']}: {selection} / {'合格' if score else '不合格'} / {x['wallSeconds']:.3f}秒 / complete={c['complete']}")
lines+=['8/8かつ退行なしの場合のみ共通43件へ進む。再試行・補正なし。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'];(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))

import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');qs=load('requests.json');gold=load('expected.PRIVATE.json');c=load('cleanup.json');assert len(r)==16 and c['temporaryPortClosed'] and c['usualVersionUnchanged']
for f,h in load('frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h
for diff in load('diff-check.json'):
 k=diff['caseId'];a=copy.deepcopy(qs[k+'-control']);a['format']['properties']['selectedQuote'].pop('enum');assert a==qs[k+'-plain']
by={arm:{x['caseId']:x for x in r if x['variant'].endswith('-'+arm)} for arm in ['control','plain']};a=by['control'];b=by['plain'];s={'casesPerCondition':8,'controlPass':sum(x['pass'] for x in a.values()),'plainPass':sum(x['pass'] for x in b.values()),'improved':[k for k in a if not a[k]['pass'] and b[k]['pass']],'regressed':[k for k in a if a[k]['pass'] and not b[k]['pass']],'adopted':False,'outsideCandidates':{}}
lines=['API Schemaのenumだけを除く比較：固定8件、各条件1回、16回。JST 2026-11-28。','差分はformat.properties.selectedQuote.enum削除のみ。選択基準・入力・候補順・埋込Schema・型・required・モデル・生成設定を固定。候補選択の指示は保持し、候補外出力も不合格。期待値は採点のみ。']
for x in r:
 key=x['variant'];d=json.loads(qs[key]['messages'][1]['content']);raw=load(key+'/response.raw.json');completion=load(key+'/completion.json');z=x.get('selection');e=gold[key];score=bool(completion['complete'] and x['ok'] and z and z['selectedQuote']==e['expectedQuote'] and [z['start'],z['end']]==e['expectedSpan']);assert x['pass']==score
 try:v=json.loads(raw['message']['content']);quote=v.get('selectedQuote');outside=isinstance(quote,str) and quote not in d['candidateQuotes']
 except Exception:quote=None;outside=False
 arm=key.rsplit('-',1)[1];s['outsideCandidates'][arm]=s['outsideCandidates'].get(arm,0)+int(outside)
 selection=f"{z['selectedQuote']} [{z['start']},{z['end']}) 候補{z['rank']}位" if z else f"選択未成立 ({x.get('error')}) / raw selectedQuote={quote} / 候補外={outside}"
 lines.append(f"{key}: {selection} / {'合格' if score else '不合格'} / {x['wallSeconds']:.3f}秒 / complete={completion['complete']}")
s['eligibleForCommon43']=s['plainPass']==8 and not s['regressed'];lines.insert(1,json.dumps(s,ensure_ascii=False));lines+=['既知8件・各1回の探索的比較。8/8かつ退行なしの場合のみ共通43件へ進む。過去の別指示・別ケースのenum追加実験とは別系列。','一時サーバー停止済み。通常設定・本体変更、再試行、補正、commit、pushなし。'];(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))

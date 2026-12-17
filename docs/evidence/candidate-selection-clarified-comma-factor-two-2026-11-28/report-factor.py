import pathlib,json,runpy,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());runpy.run_path(str(p/'report.py'));q=load('requests.json');g=load('expected.PRIVATE.json');r=load('results.json');s=load('summary.json');s['eligibleForNextValidation']=False;s['promptImprovementEstablished']=False;ix={x['variant']:x for x in r};pairs=[]
for case,time in [('RGT1','昨日'),('RGT2','先週')]:
 a=q[case+'-comma'];b=q[case+'-no-comma'];assert a['messages'][0]==b['messages'][0]
 for k in ['model','think','stream','options']:assert a[k]==b[k]
 x=json.loads(a['messages'][1]['content']);y=json.loads(b['messages'][1]['content']);z=copy.deepcopy(x);z['quote']=z['quote'].replace(time+'、',time,1);z['candidateQuotes']=[c.replace(time+'、',time) for c in z['candidateQuotes']];start=z['quote'].rindex(z['nounMentions'][0]['coreQuote']);z['nounMentions'][0].update(start=start,end=start+len(z['nounMentions'][0]['coreQuote']));assert z==y
 af=copy.deepcopy(a['format']);af['properties']['rankedQuotes']['items']['enum']=y['candidateQuotes'];assert af==b['format'];pairs.append({'caseId':case,'comma':ix[case+'-comma'],'noComma':ix[case+'-no-comma']})
for row in r:
 k=row['variant'];assert load(k+'/primary.request.json')==q[k]
 for stage in ['primary','fallback'] if row['usedFallback'] else ['primary']:
  raw=load(k+'/'+stage+'.response.raw.json');assert raw['done'] is True and raw['done_reason']=='stop' and raw['eval_count']<512 and 0<raw['prompt_eval_count']<32768
s['onlyCommaFactorVerified']=True;s['allSentRequestsAndCompletionVerified']=True;(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'pair-comparison.json').write_text(json.dumps(pairs,ensure_ascii=False,indent=2)+'\n');lines=['明確化文RGT1/RGT2の読点1要因比較。JST2026-11-28。',json.dumps(s,ensure_ascii=False),'両条件のsystemを同一に固定し、候補の読点による例文ルーティングを再計算しない。原文と対応候補の時間表現直後の読点1文字だけを削除し、API enumと位置情報を同期。モデル/生成設定/候補相対順/出力構造固定。各条件各1回。期待値は採点のみ。']
for pair in pairs:
 for arm,key in [('あり','comma'),('なし','noComma')]:
  x=pair[key];lines.append(f"{pair['caseId']} 読点{arm}: {json.dumps(x.get('selection'),ensure_ascii=False)} / 合否={x['pass']}")
lines+=['今回の2ケース各1組に限る選択結果。読点効果の一般化・元の曖昧さの原因・指示精度改善は未確認。旧試行を置換しない。採用なし。','一時サーバー停止と通常設定維持を確認。本作業で本体/commit/push変更なし。'];(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))

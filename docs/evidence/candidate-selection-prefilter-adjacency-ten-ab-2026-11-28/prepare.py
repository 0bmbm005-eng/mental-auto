# coding: utf-8
import pathlib,json,copy,itertools,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent;common=b/'candidate-selection-comma-routed-example-common43-2026-11-28';challenge=b/'candidate-selection-comma-routed-example-challenge-ten-2026-11-28';duration=b/'candidate-selection-duration-heldout-four-2026-11-28';out={};gold={};fs={};manifest=[]
cq=json.loads((common/'requests.json').read_text());cg=json.loads((common/'expected.PRIVATE.json').read_text());lookup={json.loads(q['messages'][1]['content'])['sourceId']:k for k,q in cq.items()}
for case in ['A1','RGN1','DHT4','RGT1','RGT2','T8','B3','M','T3','I']:
 if case in lookup:root=common;key=lookup[case]
 elif case=='DHT4':root=duration;key=case
 elif case=='B3':root=b/'candidate-selection-structural-fallback-nine-2026-11-28';key=case
 else:root=challenge;key=case
 q=json.loads((root/'requests.json').read_text())[key];g=json.loads((root/'expected.PRIVATE.json').read_text())[key];d=json.loads(q['messages'][1]['content']);target=next(x for x in d['nounMentions'] if x['mentionId']==d['selectionTargetId']);kept=[];removed=[]
 for candidate in d['candidateQuotes']:
  assert d['quote'].count(candidate)==1;end=d['quote'].index(candidate)+len(candidate)
  (kept if end==target['start'] else removed).append(candidate)
 assert kept and g['expectedQuote'] in kept
 filtered=copy.deepcopy(q);v=copy.deepcopy(d);v['candidateQuotes']=kept;filtered['messages'][1]['content']=json.dumps(v,ensure_ascii=False,separators=(',',':')) if removed else q['messages'][1]['content'];fmt=filtered['format']['properties']['rankedQuotes'];fmt['items']['enum']=kept;fmt['minItems']=fmt['maxItems']=len(kept)
 if removed:
  marker='出力JSON Schema:\n';system=q['messages'][0]['content'];prefix,schema=system.split(marker);embedded=json.loads(schema);embedded['properties']['rankedQuotes']['minItems']=len(kept);embedded['properties']['rankedQuotes']['maxItems']=len(kept);filtered['messages'][0]['content']=prefix+marker+json.dumps(embedded,ensure_ascii=False,indent=2)+'\n'
 assert filtered['model']==q['model'] and filtered['options']==q['options'];assert filtered['messages'][0]['content'].split('出力JSON Schema:\n')[0]==q['messages'][0]['content'].split('出力JSON Schema:\n')[0]
 for arm,body in [('control',q),('prefilter',filtered)]:
  k=case+'-'+arm;out[k]=body;gold[k]=g;f=copy.deepcopy(body);f['format']['properties']['rankedQuotes']['enum']=[list(x) for x in itertools.permutations(json.loads(body['messages'][1]['content'])['candidateQuotes'])];fs[k]=f
 manifest.append({'caseId':case,'sourceFolder':root.name,'sourceKey':key,'originalCandidates':d['candidateQuotes'],'retainedCandidates':kept,'removedCandidates':removed,'goldRetainedScoringAuditOnly':True,'routingGoldDependent':False,'bodyIdenticalWhenNoRemoval':not removed and filtered==q})
for f,v in [('requests.json',out),('fallback-requests.json',fs),('expected.PRIVATE.json',gold),('filter-manifest.json',manifest)]: (p/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
base=b/'candidate-selection-structural-fallback-nine-2026-11-28'
for f in ['benchmark.mjs','run-temporary.py','selection-guard.mjs']:(p/f).write_bytes((base/f).read_bytes())
(p/'DESIGN.txt').write_text('候補末尾が対象名詞開始位置と一致する候補だけを送信前に残す新方式。原文・候補文言と残す相対順・指示本文・モデル/設定固定。user候補配列/API enum/両Schema配列件数だけ同期。例文ルーティングは絞り込み前の元入力で固定。期待値は採点と候補保持の事前監査だけ、実行時フィルタは原文位置と対象位置だけを使う。10ケース各条件1処理、対照→絞り込みの順に直列で全件実行。変更がないケースも対照と同一本文で評価し反復差を記録。最大40HTTP、形式不正時だけ固定第2段。意味誤りによる再試行なし。ウォームアップなし。改善ありかつ退行なしの場合のみ全回帰へ。原文変更/本体変更/通常設定変更/commit/pushなし。一時サーバー停止。\n')
(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','fallback-requests.json','expected.PRIVATE.json','filter-manifest.json','selection-guard.mjs','DESIGN.txt']},indent=2)+'\n');print({'cases':len(manifest),'changedCases':[m['caseId'] for m in manifest if m['removedCandidates']]})

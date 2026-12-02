# coding: utf-8
import pathlib,json,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());rows=load('results.json');qs=load('requests.json');gs=load('expected.PRIVATE.json');manifest=load('filter-manifest.json');cleanup=load('cleanup.json');assert len(rows)==20 and cleanup['temporaryPortClosed'] and cleanup['usualVersionUnchanged']
for f,h in load('frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h
ix={r['variant']:r for r in rows};pairs=[]
for m in manifest:
 case=m['caseId'];a=ix[case+'-single'];b=ix[case+'-index'];pairs.append({'caseId':case,'candidatesChanged':bool(m['removedCandidates']),'single':a,'index':b,'improved':not a['pass'] and b['pass'],'regressed':a['pass'] and not b['pass']})
for r in rows:
 k=r['variant'];z=r.get('selection');g=gs[k];assert r['pass']==bool(r['ok'] and z and z['selectedQuote']==g['expectedQuote'] and [z['start'],z['end']]==g['expectedSpan'])
 for stage in ['primary']+(['fallback'] if r['usedFallback'] else []):
  expected=qs[k] if stage=='primary' else load('fallback-requests.json')[k];assert load(k+'/'+stage+'.request.json')==expected;raw=load(k+'/'+stage+'.response.raw.json');assert raw['done'] and raw['done_reason']=='stop' and 0<raw['prompt_eval_count']<32768 and raw['eval_count']<512
summary={'casesPerArm':10,'singlePass':sum(x['single']['pass'] for x in pairs),'indexPass':sum(x['index']['pass'] for x in pairs),'improved':[x['caseId'] for x in pairs if x['improved']],'regressed':[x['caseId'] for x in pairs if x['regressed']],'httpRequests':sum(r['requestsSent'] for r in rows),'adopted':False};summary['eligibleForFullRegression']=bool(summary['improved']) and not summary['regressed'];(p/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');(p/'pair-results.json').write_text(json.dumps(pairs,ensure_ascii=False,indent=2)+'\n')
lines=['絞り込み後の引用出力と候補番号出力の比較 JST2026-11-28',json.dumps(summary,ensure_ascii=False),'両方式で同じ絞り込み済み入力を使用。出力指示とSchemaだけ引用/候補番号へ変更。番号は固定候補配列から機械的に復元。範囲外・非整数等は失敗、補正なし。選択基準・例文・モデル・生成設定固定。期待値は採点専用。両方式1リクエストで不正時も再送なし。']
for pair in pairs:
 for arm in ['single','index']:
  r=pair[arm];z=r.get('selection');originalRank=next(m for m in manifest if m['caseId']==pair['caseId'])['originalCandidates'].index(z['selectedQuote'])+1 if z else None;lines.append(json.dumps({'caseId':pair['caseId'],'arm':arm,'selection':z,'originalCandidateRank':originalRank,'pass':r['pass'],'requestsSent':r['requestsSent']},ensure_ascii=False))
lines+=['改善あり・退行なしの場合だけ全回帰へ。未見20件と速度比較の前に採用しない。既知失敗に基づく探索であり一般精度の証明ではない。','一時サーバー停止、通常設定維持。本作業で本体変更/commit/pushなし。'];(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');print(json.dumps(summary,ensure_ascii=False))

# coding: utf-8
import pathlib,json,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');qs=load('requests.json');gs=load('expected.PRIVATE.json');ix={x['variant']:x for x in r};assert len(r)==20;assert load('cleanup.json')['temporaryPortClosed'] and load('cleanup.json')['usualVersionUnchanged']
for f,h in load('frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h
pairs=[]
for d in load('diff-check.json'):
 c=d['caseId'];a=qs[c+'-control-scope'];b=qs[c+'-examples-scope'];import copy;rev=copy.deepcopy(b);rev['messages'][0]['content']=rev['messages'][0]['content'].replace(d['added'],'',1);assert rev==a
 x=ix[c+'-control-scope'];y=ix[c+'-examples-scope'];pairs.append({'caseId':c,'control':x,'examples':y,'improved':not x['pass'] and y['pass'],'regressed':x['pass'] and not y['pass']})
for x in r:
 k=x['variant'];z=x.get('selection');g=gs[k];assert x['requestsSent']==1;assert x['pass']==bool(x['ok'] and z and z['selectedQuote']==g['expectedQuote'] and [z['start'],z['end']]==g['expectedSpan']);assert load(k+'/primary.request.json')==qs[k];raw=load(k+'/primary.response.raw.json');assert raw['done'] and raw['done_reason']=='stop' and raw['eval_count']<512 and 0<raw['prompt_eval_count']<32768
s={'casesPerArm':10,'controlPass':sum(x['control']['pass'] for x in pairs),'examplesPass':sum(x['examples']['pass'] for x in pairs),'improved':[x['caseId'] for x in pairs if x['improved']],'regressed':[x['caseId'] for x in pairs if x['regressed']],'httpRequests':20,'adopted':False};s['eligibleForFullRegression']=bool(s['improved']) and not s['regressed'];(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'pair-results.json').write_text(json.dumps(pairs,ensure_ascii=False,indent=2)+'\n');lines=['候補差分の意味役割分類に対になるラベル例を追加。JST2026-11-28。',json.dumps(s,ensure_ascii=False),'差分は例文1段落のみ。候補・原文・Schema・controller・モデル・設定固定。最終引用とコードポイント範囲の完全一致で採点。期待値は採点専用、中間役割の意味正確性に独立goldなし。']
for x in r:lines.append(json.dumps({'variant':x['variant'],'selection':x.get('selection'),'pass':x['pass'],'requestsSent':x['requestsSent']},ensure_ascii=False))
lines+=['改善あり退行なしの場合のみ全回帰へ。全回帰/未見20件/直列と2件並行の検証前に採用しない。既知失敗からの探索で一般精度の証明ではない。','一時サーバー停止、通常設定維持。本体変更/commit/pushなし。'];(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print(json.dumps(s,ensure_ascii=False))

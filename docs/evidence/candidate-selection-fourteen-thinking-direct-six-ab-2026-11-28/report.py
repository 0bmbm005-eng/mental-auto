import pathlib,json,hashlib,copy
p=pathlib.Path(__file__).resolve().parent
def load(f):return json.loads((p/f).read_text())
def save(f,x):(p/f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
r=load('results.json');q=load('requests.json');g=load('expected.PRIVATE.json')
assert len(r)==len(q)==12 and len({x['variant'] for x in r})==12
cleanup=load('cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualVersionUnchanged']
for f,h in load('frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h,f
ix={x['variant']:x for x in r};pairs=[];completion=[]
for c in ['J1','T3','H1','I','M','RGT1']:
 a=copy.deepcopy(q[c+'-control-scope']);b=copy.deepcopy(q[c+'-direct'])
 assert a['messages'][1:]==b['messages'][1:]
 for v in [a,b]:v.pop('format');v['messages']=v['messages'][1:]
 assert a==b
 x=ix[c+'-control-scope'];y=ix[c+'-direct']
 pairs.append({'caseId':c,'control':x,'direct':y,'improved':not x['pass'] and y['pass'],'regressed':x['pass'] and not y['pass']})
for x in r:
 k=x['variant'];z=x.get('selection');e=g[k];assert x['requestsSent']==1 and not x['usedFallback']
 assert x['pass']==bool(x['ok'] and z and z['selectedQuote']==e['expectedQuote'] and [z['start'],z['end']]==e['expectedSpan'])
 assert load(k+'/primary.request.json')==q[k]
 inp=json.loads(q[k]['messages'][1]['content']);assert inp['quote'][e['expectedSpan'][0]:e['expectedSpan'][1]]==e['expectedQuote']
 if z:assert inp['quote'][z['start']:z['end']]==z['selectedQuote'] and z['rank']==inp['candidateQuotes'].index(z['selectedQuote'])+1
 f=p/k/'primary.response.raw.json';raw=json.loads(f.read_text()) if f.exists() else {}
 complete=raw.get('done') is True and raw.get('done_reason')=='stop' and 0<raw.get('prompt_eval_count',0)<32768 and raw.get('eval_count',4096)<4096
 if x['ok']:assert complete
 completion.append({'variant':k,'complete':complete,'doneReason':raw.get('done_reason'),'outputTokens':raw.get('eval_count'),'error':x.get('error')})
s={'casesPerArm':6,'controlPass':sum(x['control']['pass'] for x in pairs),'directPass':sum(x['direct']['pass'] for x in pairs),'improved':[x['caseId'] for x in pairs if x['improved']],'regressed':[x['caseId'] for x in pairs if x['regressed']],'httpRequests':12,'adopted':False}
s['eligibleForFullRegression']=bool(s['improved']) and not s['regressed']
save('summary.json',s);save('pair-results.json',pairs);save('completion-audit.json',completion)
lines=['14b思考ON・中間分類と直接引用選択の固定6件比較 JST2026-11-28',json.dumps(s,ensure_ascii=False),'差分はsystem指示と出力Schema。原文・候補文言/順序・prefixComparisons・モデル・生成設定は同一。指示文も異なるため、出力形式だけの効果とは解釈しない。','全12条件を事前固定し各1回。期待値は採点だけに使用。通信失敗・打切り・不正形式は不合格。再送なし。ウォームアップなし、速度の採用評価ではない。']
for x in r:lines.append(json.dumps({'variant':x['variant'],'selection':x.get('selection'),'expected':g[x['variant']],'pass':x['pass'],'wallSeconds':x['wallSeconds'],'error':x.get('error')},ensure_ascii=False))
lines+=['改善かつ退行なしの場合のみ全66条件へ進む。全回帰・未見20件・直列/並行比較を通過するまで採用しない。','一時サーバー停止、通常設定維持。本体変更・commit・pushなし。']
(p/'REPORT.txt').write_text('\n'.join(lines)+'\n')
save('artifact-hashes.json',{str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'})
print(json.dumps(s,ensure_ascii=False))

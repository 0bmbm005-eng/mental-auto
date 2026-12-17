import pathlib,json,hashlib
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('explicit-different-plate-clause-cd-connected-rerun-2026-11-25')
read=lambda p:json.loads(p.read_text())
a=read(P/'C/evaluation.json');b=read(O/'E/evaluation.json');keys=['classificationPass','objectIdDerivationPass','connectionPass','modifierPass','overallPass'];expected=[([8,11],'今日洗っておいた',[0,8]),([20,23],'昨日台所にあった',[12,20])];rows=[]
for i,(noun,quote,span) in enumerate(expected):
 actual=next((v for v in b['occurrences'] if v['nounSpan']==noun),None)
 rows.append({'savedC':a['occurrences'][i],'actualE':actual,'expectedE':{'nounSpan':noun,'modifierQuote':quote,'modifierSpan':span},'exactRangePass':actual is not None and actual['modifierQuotes']==[quote] and actual['quoteOccurrences']==[[span]]})
h=read(O/'previous-evidence-hashes.json');unchanged=all(pathlib.Path(f).exists() and hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()==v for f,v in h.items())
r={'baseline':'保存済み再実行C。今回Cの追加実行なし。','scores':{k:{'savedC':a[k],'newE':b[k]} for k in keys},'positionAndQuoteComparison':rows,'previousEvidenceUnchanged':unchanged,'stopReason':b['stopReason']}
(O/'comparison-and-exact-ranges.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
with (O/'REPORT.txt').open('a') as f:f.write('\n保存済みCとの比較・指定範囲採点\n'+json.dumps(r,ensure_ascii=False,indent=2)+'\n')
(O/'manifest-sha256.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json' and '__pycache__' not in str(p)},indent=2)+'\n')
print(json.dumps(r,ensure_ascii=False,indent=2))

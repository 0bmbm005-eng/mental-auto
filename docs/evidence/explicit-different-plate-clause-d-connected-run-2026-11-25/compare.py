import pathlib,json,hashlib
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('explicit-different-plate-clause-c-connected-run-2026-11-25')
def read(p):return json.loads(p.read_text())
a=read(P/'C/evaluation.json');b=read(O/'D/evaluation.json');keys=['classificationPass','objectIdDerivationPass','connectionPass','modifierPass','overallPass'];expected=[([8,9],'昨日台所にあった',[0,8]),([18,19],'今日洗っておいた',[10,18])];rows=[]
for noun,quote,span in expected:
 prev=next((x for x in a['occurrences'] if x['nounSpan']==noun),None);cur=next((x for x in b['occurrences'] if x['nounSpan']==noun),None)
 rows.append({'nounSpan':noun,'savedC':prev,'newD':cur,'expectedD':{'modifierQuote':quote,'modifierSpan':span},'exactRangePass':cur is not None and cur['modifierQuotes']==[quote] and cur['quoteOccurrences']==[[span]],'idStringChanged':prev is not None and cur is not None and prev['id']!=cur['id']})
hashes=read(O/'previous-evidence-hashes.json');unchanged=all(pathlib.Path(f).exists() and hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()==h for f,h in hashes.items())
r={'comparison':{k:{'savedC':a[k],'newD':b[k]} for k in keys},'positionAndQuoteComparison':rows,'savedCEvidenceUnchanged':unchanged,'stopReason':b['stopReason']}
(O/'comparison-and-exact-ranges.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
lines=['\nC/D比較（Cは保存済み採点、Dだけ今回実行）']+[k+': C='+str(a[k])+' / D='+str(b[k]) for k in keys]+['原文位置・修飾引用対照:',json.dumps(rows,ensure_ascii=False,indent=2),'C証拠全ファイルhash保持: '+str(unchanged),'IDは入力ごとの候補列挙番号。同じID文字列が異なる入力で同じ物体を意味するとは扱わない。']
with (O/'REPORT.txt').open('a') as f:f.write('\n'.join(lines)+'\n')
(O/'manifest-sha256.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json' and '__pycache__' not in str(p)},indent=2)+'\n')
print(json.dumps(r,ensure_ascii=False,indent=2))

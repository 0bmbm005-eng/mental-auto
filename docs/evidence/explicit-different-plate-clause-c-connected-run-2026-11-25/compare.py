import pathlib,json,hashlib
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('explicit-different-plate-order-ab-connected-rerun-2026-11-25')
def read(p):return json.loads(p.read_text())
a=read(P/'A/evaluation.json');c=read(O/'C/evaluation.json');expected=[{'nounSpan':[8,9],'modifierQuote':'今日洗っておいた','modifierSpan':[0,8]},{'nounSpan':[18,19],'modifierQuote':'昨日台所にあった','modifierSpan':[10,18]}];details=[]
for e in expected:
 actual=next((x for x in c['occurrences'] if x['nounSpan']==e['nounSpan']),None)
 details.append({'expected':e,'actual':actual,'exactRangePass':actual is not None and ''.join(actual['modifierQuotes'] or [])==e['modifierQuote'] and actual['quoteOccurrences']==[[e['modifierSpan']]]})
keys=['classificationPass','objectIdDerivationPass','connectionPass','modifierPass','overallPass'];hashes=read(O/'previous-evidence-hashes.json');unchanged=all(pathlib.Path(f).exists() and hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()==h for f,h in hashes.items())
result={'baseline':'previous rerun A (no new A execution)','comparison':{k:{'previousA':a[k],'newC':c[k]} for k in keys},'exactRanges':details,'previousEvidenceUnchanged':unchanged,'stopReason':c['stopReason']}
(O/'comparison-and-exact-ranges.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
lines=['\n比較基準：前回再実行A（今回はCだけ実行）']+[k+': 前回A='+str(a[k])+' / 今回C='+str(c[k]) for k in keys]+['\n期待範囲と実際の引用・範囲',json.dumps(details,ensure_ascii=False,indent=2),'前回証拠hash保持: '+str(unchanged),'IDは候補列挙から付与。異なる入力間のID一致は同一物体の証明として扱わない。']
with (O/'REPORT.txt').open('a') as f:f.write('\n'.join(lines)+'\n')
(O/'manifest-sha256.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json' and '__pycache__' not in str(p)},indent=2)+'\n')
print('\n'.join(lines))

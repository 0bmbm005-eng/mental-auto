import pathlib,json,hashlib
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('explicit-different-plate-order-ab-connected-run-2026-11-25')
def read(p):return json.loads(p.read_text())
def save(n,x):(O/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
keys=['classificationPass','objectIdDerivationPass','connectionPass','modifierPass','overallPass'];out={};lines=['\n前回・今回比較（前回の採点は保存値、今回は新規応答を同じ採点器で採点）']
for c in ['A','B']:
 old=read(P/c/'evaluation.json');new=read(O/c/'evaluation.json');rows=[];settings={}
 for stage in ['stage1','stage2']:
  a=P/c/(stage+'.sent.request.json');b=O/c/(stage+'.sent.request.json')
  settings[stage]=a.exists() and b.exists() and read(a)==read(b)
 for x in new['occurrences']:
  prior=next((v for v in old['occurrences'] if v['nounSpan']==x['nounSpan']),None)
  rows.append({'nounSpan':x['nounSpan'],'previousId':prior['id'] if prior else None,'currentId':x['id'],'idChanged':prior is None or prior['id']!=x['id'],'previousQuotes':prior['modifierQuotes'] if prior else None,'currentQuotes':x['modifierQuotes'],'positionAndQuoteMatch':prior is not None and prior['modifierQuotes']==x['modifierQuotes'] and prior['quoteOccurrences']==x['quoteOccurrences']})
 out[c]={'scores':{k:{'previous':old[k],'current':new[k]} for k in keys},'requestsIdentical':settings,'positionBasedComparison':rows,'rawContentIdentical':{s:(P/c/(s+'.message.content.raw.txt')).read_bytes()==(O/c/(s+'.message.content.raw.txt')).read_bytes() for s in ['stage1','stage2'] if (O/c/(s+'.message.content.raw.txt')).exists()}}
 lines+=['【'+c+'】']+[k+': 前回='+str(old[k])+' / 今回='+str(new[k]) for k in keys]+[json.dumps(rows,ensure_ascii=False),'送信内容一致: '+str(settings),'応答content一致: '+str(out[c]['rawContentIdentical'])]
oldhash=read(O/'previous-evidence-hashes.json');changed=[f for f,h in oldhash.items() if not pathlib.Path(f).exists() or hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()!=h];out['previousEvidenceUnchanged']=not changed;out['changedPreviousFiles']=changed
save('comparison.json',out);lines+=['前回証拠の全保存ファイルhash保持: '+str(not changed)]
with (O/'REPORT.txt').open('a') as f:f.write('\n'.join(lines)+'\n')
save('manifest-sha256.json',{str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json' and '__pycache__' not in str(p)})
print('\n'.join(lines))

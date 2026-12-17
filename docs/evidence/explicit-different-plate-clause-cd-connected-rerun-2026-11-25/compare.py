import pathlib,json,hashlib,difflib
O=pathlib.Path(__file__).resolve().parent
read=lambda p:json.loads(p.read_text())
def save(n,x):(O/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
keys=['classificationPass','objectIdDerivationPass','connectionPass','modifierPass','overallPass'];result={};lines=['2026-11-25 JST 皿C・D 接続診断 再実行比較','各入力・各段1回、再試行なし。期待値は採点だけに使用。','モデルdigest・設定・system指示・Schemaは前回と一致。']
for c in ['C','D']:
 p=O.with_name('explicit-different-plate-clause-'+c.lower()+'-connected-run-2026-11-25');a=read(p/c/'evaluation.json');b=read(O/c/'evaluation.json');rows=[];diffs={}
 for x in b['occurrences']:
  old=next((v for v in a['occurrences'] if v['nounSpan']==x['nounSpan']),None)
  rows.append({'nounSpan':x['nounSpan'],'previous':old,'current':x,'idChanged':old is None or old['id']!=x['id'],'positionAndQuoteMatch':old is not None and old['modifierQuotes']==x['modifierQuotes'] and old['quoteOccurrences']==x['quoteOccurrences']})
 for stage in ['stage1','stage2']:
  old=(p/c/(stage+'.message.content.raw.txt')).read_text();f=O/c/(stage+'.message.content.raw.txt');new=f.read_text() if f.exists() else None
  diff=''.join(difflib.unified_diff(old.splitlines(True),(new or '').splitlines(True),fromfile='previous',tofile='current'))
  (O/c/(stage+'.content.diff.txt')).write_text(diff if new is not None else 'Current stage not executed or no parseable response.\n')
  request=O/c/(stage+'.sent.request.json');diffs[stage]={'contentByteIdentical':new is not None and old.encode()==new.encode(),'requestIdentical':request.exists() and read(request)==read(p/c/(stage+'.sent.request.json'))}
 r={'scores':{k:{'previous':a[k],'current':b[k]} for k in keys},'occurrences':rows,'responseAndRequestComparison':diffs,'stopReason':b['stopReason'],'distinctIdsAndPositionsMaintained':b['distinctIdsAndPositionsMaintained']};result[c]=r
 lines+=['\n【'+c+'】']+[k+': 前回='+str(a[k])+' / 今回='+str(b[k]) for k in keys]+[json.dumps(rows,ensure_ascii=False),'応答・送信比較: '+json.dumps(diffs,ensure_ascii=False),'停止理由: '+str(b['stopReason'])]
h=read(O/'previous-evidence-hashes.json');changed=[f for f,v in h.items() if not pathlib.Path(f).exists() or hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()!=v];result['previousEvidenceUnchanged']=not changed;result['changedPreviousFiles']=changed
lines+=['\n前回C・D証拠全ファイルhash保持: '+str(not changed),'本体保全はREPORT-C.txt / REPORT-D.txtを参照。本体変更・commit・pushなし。','位置はUnicodeコードポイント0始まりの半開区間。名詞位置はIDと送信inputの対応で確認。各1回の限定比較であり汎化性能は未確認。']
save('comparison.json',result);(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');save('manifest-sha256.json',{str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json' and '__pycache__' not in str(p)});print('\n'.join(lines))

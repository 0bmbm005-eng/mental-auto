import pathlib,json,hashlib,subprocess,importlib.util,difflib
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('explicit-different-cup-clause-e-connected-run-2026-11-25');TRIALS=['E','F1','F2','G','H']
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def module(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def extract(d,stage,m):
 raw=m.strict((d/(stage+'.response.raw.json')).read_text());content=raw['message']['content'];(d/(stage+'.message.content.raw.txt')).write_text(content)
 obj=m.strict(content);normal=raw.get('done') is True and raw.get('done_reason')=='stop' and read(d/(stage+'.transport.json'))=={'curlExitCode':0,'httpStatus':'200'}
 return obj,normal
results={};hashes=read(O/'frozen-expectation-hashes.json');lines=['2026-11-25 JST コップ E/F/G/H 5試行診断','各試行は前段1回、導出成功時に後段1回。再試行0。F1/F2は予定反復。','期待値は全試行の送信前に固定。execute.py/bridgeは期待値を読まない。','位置：Unicodeコードポイント0始まり半開区間。数値位置は候補一覧とID転送で保持し、後段の修飾引用を原文と照合。','']
for t in TRIALS:
 d=O/t;assert hashlib.sha256((d/'expected.PRIVATE.json').read_bytes()).hexdigest()==hashes[t];gold=read(d/'expected.PRIVATE.json');data=read(d/'frozen-design/stage1/public/input.json');m=module('runtime_'+t,d/'frozen-design/stage1/runtime.py');bridge=module('bridge_'+t,d/'frozen-design/connected_runtime.py');r=read(d/'derivation-and-connection.json') if (d/'derivation-and-connection.json').exists() else {};cr=r.get('classificationRuntime') or {};actual={x['id']:x['category'] for x in cr.get('classifications') or []};targets=[x for x in data['candidates'] if x['surface']=='コップ'];ids=[x['id'] for x in targets]
 scores={'classificationPass':cr.get('status')=='ready' and actual==gold['classification'],'objectIdDerivationPass':r.get('derivationAuditPass') is True and r.get('derivedIds')==ids,'connectionPass':None,'modifierPass':None};details=[];actual1=None;actual2=None;errors=[];stop=read(d/'stop-reason.json') if (d/'stop-reason.json').exists() else None
 try:actual1,_=extract(d,'stage1',m)
 except Exception as e:errors.append('stage1: '+str(e))
 if (d/'stage2.sent.request.json').exists():
  req=read(d/'stage2.sent.request.json');inp=json.loads(req['messages'][1]['content']);expected_mentions=[{'mentionId':x['id'],'coreQuote':x['surface'],'start':x['start'],'end':x['end']} for x in targets]
  scores['connectionPass']=bridge.audit((d/'stage1.response.raw.json').read_text(),read(d/'stage1.transport.json'),inp,req,actual_derived=r.get('derivedIds')) and inp['nounMentions']==expected_mentions
  try:
   actual2,normal=extract(d,'stage2',m);schema_errors=m.schema_errors(actual2,req['format']);maps=actual2.get('mappings',[]);byid={x['mentionId']:x['modifierQuotes'] for x in maps};coverage=len(maps)==len(ids) and set(byid)==set(ids);errors+=schema_errors
   for target,e in zip(targets,gold['occurrences']):
    quotes=byid.get(target['id']);aligned=[];cursor=e['modifierSpans'][0][0] if e['modifierSpans'] else None;valid=isinstance(quotes,list)
    if e['modifierSpans']:
     for q in quotes or []:
      if not q or data['quote'][cursor:cursor+len(q)]!=q:valid=False;break
      aligned.append([cursor,cursor+len(q)]);cursor+=len(q)
     valid=valid and bool(quotes) and cursor==e['modifierSpans'][0][1]
    else:valid=quotes==[]
    valid=valid and [target['start'],target['end']]==e['nounSpan']
    details.append({'id':target['id'],'nounSpan':[target['start'],target['end']],'actualModifierQuotes':quotes,'alignedModifierSpans':aligned,'expected':e,'pass':valid})
   scores['modifierPass']=normal and not schema_errors and coverage and all(x['pass'] for x in details)
   if not normal and stop is None:stop={'stage':'stage2','reason':'abnormal completion'}
   if schema_errors or not coverage:
    if stop is None:stop={'stage':'stage2 validation','reason':schema_errors or 'ID coverage mismatch'}
  except Exception as e:
   scores['modifierPass']=False;errors.append(str(e));stop=stop or {'stage':'stage2 parsing','reason':str(e)}
 scores['overallPass']=all(v is True for v in scores.values());first=next((k for k in ['classificationPass','objectIdDerivationPass','connectionPass','modifierPass'] if scores[k] is not True),None)
 result={**scores,'firstFailedStage':first,'stop':stop,'errors':errors,'actualClassification':actual1,'actualMappings':actual2,'derivedIds':r.get('derivedIds'),'occurrences':details,'distinctIdsAndPositionsMaintained':scores['connectionPass'] is True and len(set(ids))==len(targets) and len({(x['start'],x['end']) for x in targets})==len(targets)};save(d/'evaluation.json',result);results[t]=result
 lines+=['【'+t+'】 '+data['quote'],json.dumps(result,ensure_ascii=False,indent=2),'']
def comparison(label,oldpath,newpath,oldocc,newocc):
 def normalized(occ):return [{'nounSpan':x['nounSpan'],'quotes':x.get('actualModifierQuotes',x.get('modifierQuotes'))} for x in occ]
 comp={'positionAndQuotesIdentical':normalized(oldocc)==normalized(newocc),'previous':normalized(oldocc),'current':normalized(newocc),'idsIdentical':[x['id'] for x in oldocc]==[x['id'] for x in newocc],'responseContentIdentical':{}}
 for stage in ['stage1','stage2']:
  a=oldpath/(stage+'.message.content.raw.txt');b=newpath/(stage+'.message.content.raw.txt');same=a.exists() and b.exists() and a.read_bytes()==b.read_bytes();comp['responseContentIdentical'][stage]=same
  text=''.join(difflib.unified_diff(a.read_text().splitlines(True) if a.exists() else [],b.read_text().splitlines(True) if b.exists() else [],fromfile='previous',tofile='current'));(O/(label+'.'+stage+'.diff.txt')).write_text(text)
 return comp
comparisons={'E_saved_vs_current':comparison('E-comparison',P/'E',O/'E',read(P/'E/evaluation.json')['occurrences'],results['E']['occurrences']),'F1_vs_F2':comparison('F-comparison',O/'F1',O/'F2',results['F1']['occurrences'],results['F2']['occurrences'])};save(O/'comparison.json',comparisons);save(O/'summary.json',results)
previous=read(O/'previous-evidence-hashes.json');unchanged=all(pathlib.Path(f).exists() and hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()==h for f,h in previous.items());after={'status':subprocess.check_output(['git','status','--short']).decode(),'diffHash':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'head':subprocess.check_output(['git','rev-parse','HEAD']).decode()};save(O/'preservation-after.json',after);before=read(O/'preservation-before.json');preserved=all(before[k]==after[k] for k in ['head','diffHash']);save(O/'preservation-result.json',{'previousEvidenceUnchanged':unchanged,'trackedChangesAndHeadUnchanged':preserved,'frozenExpectationsUnchanged':True})
table=['試行 | 5分類 | 物体ID導出 | 接続一致 | 修飾対応 | 全体','--- | --- | --- | --- | --- | ---']
for t,r in results.items():table.append(t+' | '+' | '.join('合格' if r[k] is True else '未実行' if r[k] is None else '不合格' for k in ['classificationPass','objectIdDerivationPass','connectionPass','modifierPass','overallPass']))
lines+=['\n5試行一覧','\n'.join(table),'\n比較',json.dumps(comparisons,ensure_ascii=False,indent=2),'既存追跡変更/HEAD保持: '+str(preserved),'基準証拠保持: '+str(unchanged),'本体変更・commit・pushなし。限定5試行の結果であり一般的品質は未確認。'];(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');save(O/'manifest-sha256.json',{str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json' and '__pycache__' not in str(p)});print('\n'.join(table));print(json.dumps(comparisons,ensure_ascii=False));print('preserved',preserved,unchanged)
for t,r in results.items():
 if not r['overallPass']:print('FAIL',t,json.dumps(r,ensure_ascii=False))

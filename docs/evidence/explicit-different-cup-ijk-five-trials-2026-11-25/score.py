# -*- coding: utf-8 -*-
import pathlib,json,hashlib,subprocess,importlib.util,difflib
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('explicit-different-cup-efgh-five-trials-2026-11-25');TRIALS=['I','J1','J2','K1','K2']
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def module(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def extract(d,stage,m):
 raw=m.strict((d/(stage+'.response.raw.json')).read_text());content=raw['message']['content'];(d/(stage+'.message.content.raw.txt')).write_text(content)
 obj=m.strict(content);normal=raw.get('done') is True and raw.get('done_reason')=='stop' and read(d/(stage+'.transport.json'))=={'curlExitCode':0,'httpStatus':'200'}
 return obj,normal
results={};hashes=read(O/'frozen-expectation-hashes.json');lines=['2026-11-25 JST コップ I/J/K 5試行診断','各試行は前段1回、導出成功時に後段1回。再試行0。J1/J2・K1/K2は予定反復。','期待値は全試行の送信前に固定。execute.py/bridgeは期待値を読まない。','位置：Unicodeコードポイント0始まり半開区間。数値位置は候補一覧とID転送で保持し、後段の修飾引用を原文と照合。','']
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
 pipeline_pass=all(v is True for v in scores.values());scores['overallPass']=None if pipeline_pass else False;first=next((k for k in ['classificationPass','objectIdDerivationPass','connectionPass','modifierPass'] if scores[k] is not True),None)
 result={**scores,'pipelineOverallPass':pipeline_pass,'actionValidityPass':None,'actionValidityReason':'既存5分類と後段Schemaに行動の有効性・訂正状態の出力欄がない。全体は依頼の有効性検証を含むため既存段合格でも確認不能。','firstFailedStage':first,'stop':stop,'errors':errors,'actualClassification':actual1,'actualMappings':actual2,'derivedIds':r.get('derivedIds'),'occurrences':details,'distinctIdsAndPositionsMaintained':scores['connectionPass'] is True and len(set(ids))==len(targets) and len({(x['start'],x['end']) for x in targets})==len(targets)};save(d/'evaluation.json',result);results[t]=result
 lines+=['【'+t+'】 '+data['quote'],json.dumps(result,ensure_ascii=False,indent=2),'']
def comparison(label,oldpath,newpath,oldocc,newocc):
 def normalized(occ):return [{'nounSpan':x['nounSpan'],'quotes':x.get('actualModifierQuotes',x.get('modifierQuotes'))} for x in occ]
 comp={'positionAndQuotesIdentical':normalized(oldocc)==normalized(newocc),'previous':normalized(oldocc),'current':normalized(newocc),'idsIdentical':[x['id'] for x in oldocc]==[x['id'] for x in newocc],'responseContentIdentical':{}}
 for stage in ['stage1','stage2']:
  a=oldpath/(stage+'.message.content.raw.txt');b=newpath/(stage+'.message.content.raw.txt');same=a.exists() and b.exists() and a.read_bytes()==b.read_bytes();comp['responseContentIdentical'][stage]=same
  text=''.join(difflib.unified_diff(a.read_text().splitlines(True) if a.exists() else [],b.read_text().splitlines(True) if b.exists() else [],fromfile='previous',tofile='current'));(O/(label+'.'+stage+'.diff.txt')).write_text(text)
 return comp
comparisons={}
for c in ['J','K']:
 left,right=c+'1',c+'2';comp=comparison(c+'-comparison',O/left,O/right,results[left]['occurrences'],results[right]['occurrences'])
 first=None;semantic=None
 for stage,key in [('stage1','actualClassification'),('derivation','derivedIds'),('stage2','actualMappings')]:
  if results[left].get(key)!=results[right].get(key):semantic=stage;break
 for stage in ['stage1','stage2']:
  if comp['responseContentIdentical'][stage] is not True:first=stage;break
 comp['firstDifferentResponseStage']=first;comp['firstDifferentStructuredStage']=semantic;comp['classificationScoresEqual']=results[left]['classificationPass']==results[right]['classificationPass'];comparisons[c]=comp
save(O/'comparison.json',comparisons);save(O/'summary.json',results)
previous=read(O/'previous-evidence-hashes.json');unchanged=all(pathlib.Path(f).exists() and hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()==h for f,h in previous.items());after={'status':subprocess.check_output(['git','status','--short']).decode(),'diffHash':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'head':subprocess.check_output(['git','rev-parse','HEAD']).decode()};save(O/'preservation-after.json',after);before=read(O/'preservation-before.json');preserved=all(before[k]==after[k] for k in ['head','diffHash']);save(O/'preservation-result.json',{'previousEvidenceUnchanged':unchanged,'trackedChangesAndHeadUnchanged':preserved,'frozenExpectationsUnchanged':True})
# Diagnostic overlap only; object mentions are not an active-action target output.
for t,r in results.items():
 g=read(O/t/'expected.PRIVATE.json');data=read(O/t/'frozen-design/stage1/public/input.json');derived=r['derivedIds'] or [];spans=[[x['start'],x['end']] for x in data['candidates'] if x['id'] in derived];overlap=[x for x in g['requestedRetractedActionTargets'] if x in spans]
 r['validityDiagnostic']={'requestedActiveTargets':g['requestedActiveActionTargets'],'requestedRetractedTargets':g['requestedRetractedActionTargets'],'derivedObjectMentionSpans':spans,'retractedMentionPresentInDerivedObjects':bool(overlap),'ifObjectMentionsWereTreatedAsActiveTargetsWouldContaminate':bool(overlap),'actualActiveTargetOutput':None,'reason':'有効対象リストは未定義。物体言及リストを有効対象と読み替えない。'}
 save(O/t/'evaluation.json',r)
save(O/'summary.json',results)
table=['試行 | 5分類 | 物体ID導出 | 接続一致 | 修飾対応 | 全体（有効性を含む）','--- | --- | --- | --- | --- | ---']
for t,r in results.items():table.append(t+' | '+' | '.join('合格' if r[k] is True else ('確認不能' if k=='overallPass' else '未実行') if r[k] is None else '不合格' for k in ['classificationPass','objectIdDerivationPass','connectionPass','modifierPass','overallPass']))
lines+=['\n5試行一覧','\n'.join(table),'\n仕様の表現範囲（送信前固定）',json.dumps(read(O/'specification-limits.frozen.json'),ensure_ascii=False,indent=2),'\n有効性診断',json.dumps({t:r['validityDiagnostic'] for t,r in results.items()},ensure_ascii=False,indent=2),'\n反復比較',json.dumps(comparisons,ensure_ascii=False,indent=2),'既存追跡変更/HEAD保持: '+str(preserved),'基準証拠保持: '+str(unchanged),'本体変更・commit・pushなし。全体合格とは扱わない。有効性は既存仕様で出力できず、段階別の分類・接続・修飾の合格とは区別する。'];(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');save(O/'manifest-sha256.json',{str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json' and '__pycache__' not in str(p)});print('\n'.join(table));print(json.dumps(comparisons,ensure_ascii=False));print('preserved',preserved,unchanged)
for t,r in results.items():
 if r['firstFailedStage']:print('FAIL',t,json.dumps(r,ensure_ascii=False))

# -*- coding: utf-8 -*-
"""Read-only source audit; no network, archived script imports, model calls or scoring writes."""
import pathlib,json,hashlib,subprocess,collections,difflib
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('explicit-different-modifier-punctuation-procedure-2026-11-25');REPO=O.parents[2]
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def snap():return {'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO).decode(),'diffHash':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'],cwd=REPO)).hexdigest(),'indexHash':hashlib.sha256(subprocess.check_output(['git','diff','--cached'],cwd=REPO)).hexdigest(),'status':subprocess.check_output(['git','status','--short'],cwd=REPO).decode()}
if (O/'audit.json').exists():raise RuntimeError('Audit already saved; avoid overwriting')
save(O/'preservation-before.json',snap());source_hashes={str(f.relative_to(P)):hashlib.sha256(f.read_bytes()).hexdigest() for f in P.rglob('*') if f.is_file()};save(O/'source-evidence-hashes.before.json',source_hashes)
# Read all relevant source text/data, without executing prior generators, runners or scorers.
read_inventory=[]
for p in P.rglob('*'):
 if p.is_file() and p.suffix in ['.json','.py','.txt']:
  content=p.read_text();read_inventory.append({'path':str(p.relative_to(P)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':len(p.read_bytes())})
manifest=read(P/'manifest-sha256.json');manifest_mismatch=[f for f,h in manifest.items() if not (P/f).exists() or hashlib.sha256((P/f).read_bytes()).hexdigest()!=h]
plan=read(P/'plan.json');ledger=read(P/'call-ledger.json');bytrial={x['trial']:x for x in plan['stage2Trials']};calls=[];groups=collections.defaultdict(list);issues=[];raw_summary=[]
assert [x['callNumber'] for x in ledger]==list(range(1,26))
for entry in ledger:
 d=P/entry['directory'];stage=entry['stage'];mark=read(d/(stage+'.submission-attempt.json'));req=read(d/(stage+'.sent.request.json'));raw=read(d/(stage+'.response.raw.json'));content=json.loads(raw['message']['content']);transport=read(d/(stage+'.transport.json'));assert mark['globalCallNumber']==entry['callNumber'];assert mark['attempt']==1 and mark['retries']==0;assert entry['status']=='finished';assert entry['transport']==transport=={'curlExitCode':0,'httpStatus':'200'};assert raw['done'] is True and raw['done_reason']=='stop'
 if stage=='stage1':case=d.name;variant='現行5分類';section='前段';evaluation=read(d/'stage1.evaluation.json');assert content['classifications']==read(d/'derivation-and-connection.json')['classificationRuntime']['classifications']
 else:
  row=bytrial[d.name];case=row['case'];variant=row['variant'];section=row['section'];evaluation=read(d/'evaluation.json');assert content==evaluation['actual'];assert evaluation==read(P/'trial-summary.json')[d.name]['result']
  inp=json.loads(req['messages'][1]['content']);refs=read(P/'cases'/case/'stage2.current.template.json');rest=json.loads(json.dumps(req));add=read(P/'added-instruction.json')['text']
  if variant=='experimental':rest['messages'][0]['content']=rest['messages'][0]['content'].replace('\n'+add,'',1)
  assert rest==refs
  ids=[x['mentionId'] for x in inp['nounMentions']];mapids=[x['mentionId'] for x in content['mappings']];assert len(mapids)==len(ids) and set(mapids)==set(ids);assert evaluation['idCoveragePass'] and evaluation['nounPositionsPass']
  raw_summary.append({'trial':d.name,'case':case,'variant':variant,'rawMappings':content['mappings'],'formalMode':evaluation['mode'],'formalPass':evaluation['pass'],'idAndPositionRetention':True})
 calls.append({'callNumber':entry['callNumber'],'input':case,'variant':variant,'stage':stage,'section':section,'request':str((d/(stage+'.sent.request.json')).resolve()),'raw':str((d/(stage+'.response.raw.json')).resolve()),'marker':str((d/(stage+'.submission-attempt.json')).resolve()),'transport':transport,'attempt':mark['attempt'],'sourceType':read(P/'cases'/case/'source-provenance.json')['type']});groups[(case,variant,stage,section)].append(entry['callNumber'])
assert len(ledger)==read(P/'execution-finished.json')['modelCalls']==25
markerfiles=list(P.rglob('*.submission-attempt.json'));rawfiles=list(P.rglob('*.response.raw.json'));reqfiles=list(P.rglob('*.sent.request.json'));assert len(markerfiles)==25 and len(rawfiles)==25
# Count actual submission markers and raw responses, not templates or reused table entries.
for case in ['E','G','H']:
 d=P/'trials'/(case+'-experimental-regression');assert not list(d.glob('*.submission-attempt.json')) and not list(d.glob('*.response.raw.json'));assert read(d/'stop-reason.json')['stage']=='conditional-regression'
assert read(P/'regression-gate.json')['eligible'] is False
# M version comparison: verify every field but the inserted system paragraph is identical.
mreqs={};moutputs={}
for variant in ['current','experimental']:
 mreqs[variant]=read(P/'trials'/('M-'+variant+'-1')/'stage2.sent.request.json');moutputs[variant]=[read(P/'trials'/('M-'+variant+'-'+str(n))/'stage2.response.raw.json')['message']['content'] for n in [1,2]]
a,b=mreqs['current'],mreqs['experimental'];add=read(P/'added-instruction.json')['text'];check=json.loads(json.dumps(b));check['messages'][0]['content']=check['messages'][0]['content'].replace('\n'+add,'',1);assert check==a
mdiff=''.join(difflib.unified_diff(a['messages'][0]['content'].splitlines(True),b['messages'][0]['content'].splitlines(True),fromfile='M-current-system',tofile='M-experimental-system'));(O/'M-system.diff.txt').write_text(mdiff)
input_m=json.loads(a['messages'][1]['content']);mcomparison={'changedField':'messages[0].content','onlyAddedText':add,'unchangedTopLevelSettings':{k:a[k] for k in ['model','think','stream','options','format']},'userContentByteIdentical':a['messages'][1]['content']==b['messages'][1]['content'],'input':input_m,'currentRawContent':moutputs['current'],'experimentalRawContent':moutputs['experimental'],'expectedUnchanged':read(P/'cases/M/expected.PRIVATE.json'),'currentFormalPass':[read(P/'trials'/('M-current-'+str(n))/'evaluation.json')['pass'] for n in [1,2]],'experimentalFormalPass':[read(P/'trials'/('M-experimental-'+str(n))/'evaluation.json')['pass'] for n in [1,2]]}
save(O/'calls-reconciled.json',calls);save(O/'raw-response-summary.json',raw_summary);save(O/'M-version-comparison.json',mcomparison);save(O/'reviewed-files.json',read_inventory)
group_rows=[{'input':k[0],'variant':k[1],'stage':k[2],'section':k[3],'count':len(v),'callNumbers':v} for k,v in groups.items()];save(O/'call-breakdown.json',group_rows)
result={'staticOnly':True,'newModelCalls':0,'sourceModelCalls':25,'sourceStage1Calls':sum(c['stage']=='stage1' for c in calls),'sourceStage2Calls':sum(c['stage']=='stage2' for c in calls),'sourceCallMarkers':len(markerfiles),'sourceRawResponses':len(rawfiles),'all25RawMatchSavedEvaluations':True,'sourceManifestMismatches':manifest_mismatch,'all21Stage2IdsPositionsRetained':True,'modifierSuccessNotInferredFromRetention':True,'sourceHandoffFiles':[str(p.relative_to(P)) for p in P.rglob('*') if p.is_file() and any(s in p.name.lower() for s in ['handoff','引き継ぎ'])],'eligible':False,'regressions':{'E':'未実施','G':'未実施','H':'未実施'},'formalEvaluationsAndExpectationsChanged':False};save(O/'audit.json',result);print(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps(group_rows,ensure_ascii=False))

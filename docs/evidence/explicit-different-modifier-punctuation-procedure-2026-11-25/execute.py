# -*- coding: utf-8 -*-
import subprocess,datetime,importlib.util,json,copy
from common import ROOT,read,save,evaluate
plan=read(ROOT/'plan.json');ledger=[];dead=False
# Never retry or replay this script.
if (ROOT/'execution-started.json').exists():raise RuntimeError('Execution already started; retries forbidden')
save(ROOT/'execution-started.json',{'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'modelCallLimit':29})
def call(d,stage):
 global dead
 if dead:raise RuntimeError('Ollama unavailable; all remaining calls stopped')
 if len(ledger)>=29:raise RuntimeError('Model call budget reached')
 marker=d/(stage+'.submission-attempt.json')
 if marker.exists():raise RuntimeError('Duplicate call forbidden')
 save(marker,{'attempt':1,'retries':0,'globalCallNumber':len(ledger)+1,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
 ledger.append({'callNumber':len(ledger)+1,'directory':str(d.relative_to(ROOT)),'stage':stage,'status':'started'});save(ROOT/'call-ledger.json',ledger)
 r=subprocess.run(['curl','--silent','--show-error','--connect-timeout','5','--max-time','180','-D',str(d/(stage+'.headers.txt')),'-o',str(d/(stage+'.response.raw.json')),'-w','%{http_code}','-H','Content-Type: application/json','--data-binary','@'+str(d/(stage+'.sent.request.json')),'http://127.0.0.1:11434/api/chat'],capture_output=True,text=True)
 (d/(stage+'.stderr.txt')).write_text(r.stderr);t={'curlExitCode':r.returncode,'httpStatus':r.stdout};save(d/(stage+'.transport.json'),t);ledger[-1].update(status='finished',transport=t);save(ROOT/'call-ledger.json',ledger)
 if r.returncode in [5,6,7] or r.stdout=='000' and r.returncode==28:dead=True;save(ROOT/'ollama-unavailable.json',{'during':ledger[-1],'reason':r.stderr})
 return t
def load_module(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
# Model/digest availability preflight; not a model generation call.
r=subprocess.run(['curl','--silent','--show-error','--connect-timeout','5','--max-time','180','http://127.0.0.1:11434/api/tags'],capture_output=True,text=True);(ROOT/'tags.stderr.txt').write_text(r.stderr);(ROOT/'tags.raw.json').write_text(r.stdout)
try:
 if r.returncode!=0:raise ValueError(r.stderr)
 models=json.loads(r.stdout)['models'];actual=next(x for x in models if x['name']=='qwen3.5:9b');baseline=read(ROOT.parent/'explicit-different-cup-il-four-trials-2026-11-25/tags.raw.json');prior=next(x for x in baseline['models'] if x['name']=='qwen3.5:9b');assert actual['digest']==prior['digest'];save(ROOT/'model-preflight.json',{'pass':True,'digest':actual['digest']})
except Exception as e:
 dead=True;save(ROOT/'ollama-unavailable.json',{'during':'preflight','reason':str(e)});save(ROOT/'model-preflight.json',{'pass':False,'reason':str(e)})
for case in plan['stage1Cases']:
 d=ROOT/'cases'/case
 if dead:save(d/'stop-reason.json',{'stage':'stage1','reason':'Ollama unavailable'});continue
 try:
  t=call(d,'stage1');m=load_module('connected_'+case,d/'frozen-design/connected_runtime.py');raw=(d/'stage1.response.raw.json').read_text() if (d/'stage1.response.raw.json').exists() else '{}';b=m.bridge(raw,t);save(d/'derivation-and-connection.json',b)
  if b['status']!='ready':save(d/'stop-reason.json',{'stage':'stage1/derivation','reason':b.get('errors') or b['status']});continue
  save(d/'stage2.current.template.json',b['request']);print(case+' stage1 ready',flush=True)
 except Exception as e:save(d/'stop-reason.json',{'stage':'stage1/derivation','reason':str(e)})
add=read(ROOT/'added-instruction.json')['text']
def run_trial(row):
 global dead
 d=ROOT/'trials'/row['trial'];d.mkdir(parents=True);template=ROOT/'cases'/row['case']/'stage2.current.template.json'
 if dead or not template.exists():save(d/'stop-reason.json',{'stage':'before-stage2','reason':'Ollama unavailable' if dead else 'stage1 IDs/input not derivable'});return
 try:
  req=read(template)
  if row['variant']=='experimental':req['messages'][0]['content']=req['messages'][0]['content'].replace('\n\nコードフェンス','\n'+add+'\n\nコードフェンス',1)
  save(d/'stage2.sent.request.json',req);call(d,'stage2');result=evaluate(d,row['case']);save(d/'evaluation.json',result);print(row['trial']+' '+str(result['pass']),flush=True)
 except Exception as e:save(d/'stop-reason.json',{'stage':'stage2','reason':str(e)})
for row in plan['stage2Trials']:
 if row['section']!='conditional-regression':run_trial(row)
# Gold read only by evaluator, after responses; eligibility controls conditional regression only.
checks={}
for row in plan['stage2Trials']:
 if row['section']=='procedure':
  p=ROOT/'trials'/row['trial']/'evaluation.json';checks[row['trial']]=p.exists() and read(p).get('pass') is True
eligible=all(checks.values()) and len(checks)==10;save(ROOT/'regression-gate.json',{'eligible':eligible,'checks':checks,'reason':'All 10 experimental trials passed' if eligible else 'At least one experimental trial failed or was not executed'})
for row in plan['stage2Trials']:
 if row['section']=='conditional-regression':
  if eligible:run_trial(row)
  else:
   d=ROOT/'trials'/row['trial'];d.mkdir(parents=True);save(d/'stop-reason.json',{'stage':'conditional-regression','reason':'Not executed because experimental eligibility conditions were not met'})
save(ROOT/'execution-finished.json',{'modelCalls':len(ledger),'maximum':29,'ollamaUnavailable':dead,'regressionEligible':eligible});print('Finished calls='+str(len(ledger))+' gate='+str(eligible),flush=True)

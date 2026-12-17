# -*- coding: utf-8 -*-
import json,pathlib,subprocess,importlib.util,sys
O=pathlib.Path(__file__).resolve().parent
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def call(d,stage):
 marker=d/(stage+'.submission-attempt.json')
 if marker.exists():raise RuntimeError('No retries: attempt already recorded')
 save(marker,{'attempt':1,'retries':0})
 r=subprocess.run(['curl','--silent','--show-error','--connect-timeout','5','--max-time','180','-D',str(d/(stage+'.headers.txt')),'-o',str(d/(stage+'.response.raw.json')),'-w','%{http_code}','-H','Content-Type: application/json','--data-binary','@'+str(d/(stage+'.sent.request.json')),'http://127.0.0.1:11434/api/chat'],capture_output=True,text=True)
 (d/(stage+'.stderr.txt')).write_text(r.stderr)
 t={'curlExitCode':r.returncode,'httpStatus':r.stdout};save(d/(stage+'.transport.json'),t)
 return t
# Only public requests and actual raw responses. No expectation reads.
for trial in ['I1','I2','L1','L2']:
 try:call(O/trial,'stage2');print(trial+' revised complete',flush=True)
 except Exception as e:save(O/trial/'stop-reason.json',{'stage':'stage2','reason':str(e)})
d=O/'M';f=d/'frozen-design'
try:
 spec=importlib.util.spec_from_file_location('connected_M',f/'connected_runtime.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);t=call(d,'stage1');raw=(d/'stage1.response.raw.json').read_text() if (d/'stage1.response.raw.json').exists() else '{}';result=m.bridge(raw,t);save(d/'derivation-and-connection.json',result)
 if result['status']=='ready':
  for variant in ['current','revised']:
   target=d/variant;target.mkdir();r=json.loads(json.dumps(result['request']))
   if variant=='revised':
    added='対象名詞を限定する部分を原文から引用し、文全体の順序や主動作の時点を示す語句は引用範囲から外す。'
    r['messages'][0]['content']=r['messages'][0]['content'].replace('\n\nコードフェンス','\n'+added+'\n\nコードフェンス',1)
   save(target/'stage2.sent.request.json',r)
   try:call(target,'stage2');print('M '+variant+' complete',flush=True)
   except Exception as e:save(target/'stop-reason.json',{'stage':'stage2','reason':str(e)})
 else:save(d/'stop-reason.json',{'stage':'stage1/derivation','reason':result.get('errors') or result['status']})
except Exception as e:save(d/'stop-reason.json',{'stage':'M','reason':str(e)})

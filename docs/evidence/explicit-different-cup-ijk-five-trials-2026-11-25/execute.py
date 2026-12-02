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
for case in ['I','J1','J2','K1','K2']:
 d=O/case;f=d/'frozen-design';stage='stage1'
 try:
  spec=importlib.util.spec_from_file_location('connected_'+case,f/'connected_runtime.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  t=call(d,'stage1');raw=(d/'stage1.response.raw.json').read_text() if (d/'stage1.response.raw.json').exists() else '{}'
  result=m.bridge(raw,t);save(d/'derivation-and-connection.json',result)
  if result['status']!='ready':
   save(d/'stop-reason.json',{'stage':'stage1/derivation','reason':result.get('errors') or result['status']});print(case+' stopped before stage2',flush=True);continue
  save(d/'stage2.sent.request.json',result['request']);stage='stage2';transport=call(d,'stage2')
  if transport!={'curlExitCode':0,'httpStatus':'200'}:save(d/'stop-reason.json',{'stage':stage,'reason':transport})
  print(case+' complete',flush=True)
 except Exception as e:
  save(d/'stop-reason.json',{'stage':stage,'reason':str(e)});print(case+' stopped: '+str(e),flush=True)

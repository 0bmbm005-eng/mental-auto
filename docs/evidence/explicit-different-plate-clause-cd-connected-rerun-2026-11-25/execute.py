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
for case in ['C','D']:
 d=O/case;f=d/'frozen-design'
 spec=importlib.util.spec_from_file_location('connected_'+case,f/'connected_runtime.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 t=call(d,'stage1');raw=(d/'stage1.response.raw.json').read_text() if (d/'stage1.response.raw.json').exists() else '{}'
 result=m.bridge(raw,t);save(d/'derivation-and-connection.json',result)
 # Runtime gate only: require two distinct plate occurrences from fresh classification.
 selected=result.get('input',{}).get('nounMentions',[]) if result.get('input') else []
 plates=[x for x in selected if x['coreQuote']=='皿']
 if result['status']!='ready' or len(plates)!=2 or len({x['mentionId'] for x in plates})!=2 or len({(x['start'],x['end']) for x in plates})!=2:
  save(d/'stop-reason.json',{'reason':'Fresh classification did not yield two distinct plate IDs/positions or runtime validation failed','runtimeStatus':result['status']});continue
 save(d/'stage2.sent.request.json',result['request']);call(d,'stage2')
 print(case+' complete',flush=True)

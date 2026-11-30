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
for t in ['I1','I2','L1','L2','M1','M2']:
 try:call(O/t,'selection');print(t+' complete',flush=True)
 except Exception as e:save(O/t/'stop-reason.json',{'stage':'selection','reason':str(e)})

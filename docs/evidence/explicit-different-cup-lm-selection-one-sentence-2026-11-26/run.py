import json,pathlib,hashlib,subprocess,datetime
O=pathlib.Path(__file__).resolve().parent
P=O.with_name('explicit-different-cup-ilm-candidate-selection-six-trials-2026-11-25')
def read(p): return json.loads(p.read_text())
def save(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
a=read(O/'L1/selection.sent.request.json')
before=subprocess.check_output(['git','diff','HEAD']);head=subprocess.check_output(['git','rev-parse','HEAD'])
oldhash={str(p):sha(p) for p in P.rglob('*') if p.is_file()}
pre={'onlySpecifiedSentenceAdded': True, 'addedSentence': '対象を限定する時間表現は残し、出来事の順序をつなぐだけの語句は引用に含めない。', 'model': 'qwen3.5:9b', 'options': {'temperature': 0, 'seed': 42, 'num_predict': 512}, 'think': False, 'stream': False, 'plannedCalls': 2, 'retries': 0}
save(O/'preflight.json',pre)
r=subprocess.run(['curl','--silent','--show-error','--connect-timeout','5','--max-time','15','http://127.0.0.1:11434/api/tags'],capture_output=True)
(O/'tags.raw.json').write_bytes(r.stdout)
assert r.returncode==0,r.stderr
old=next(m for m in read(P/'tags.raw.json')['models'] if m['name']==a['model'])
new=next(m for m in json.loads(r.stdout)['models'] if m['name']==a['model'])
pre['previousModelDigest']=old['digest'];pre['currentModelDigest']=new['digest'];pre['sameModelDigest']=old['digest']==new['digest'];save(O/'preflight.json',pre)
assert pre['sameModelDigest'],'model digest differs; no generation performed'
print(json.dumps(pre,ensure_ascii=False),flush=True)
results={}
for t in ['L1','M1']:
 d=O/t;d.mkdir(exist_ok=True)
 marker=d/'submission-attempt.json'
 assert not marker.exists(),'No additional attempts allowed'
 save(marker,{'attempt':1,'timestamp':datetime.datetime.now(datetime.timezone.utc).isoformat(),'retries':0})
 r=subprocess.run(['curl','--silent','--show-error','--connect-timeout','5','--max-time','180','-D',str(d/'selection.headers.txt'),'-o',str(d/'selection.response.raw.json'),'-w','%{http_code}','-H','Content-Type: application/json','--data-binary','@'+str(d/'selection.sent.request.json'),'http://127.0.0.1:11434/api/chat'],capture_output=True,text=True)
 (d/'selection.stderr.txt').write_text(r.stderr);save(d/'transport.json',{'exitCode':r.returncode,'httpStatus':r.stdout})
 gold=read(d/'expected.PRIVATE.json')
 req=read(d/'selection.sent.request.json');inp=json.loads(req['messages'][1]['content']);ev={'candidateOrder':inp['candidateQuotes'],'pass':False}
 try:
  raw=read(d/'selection.response.raw.json');content=raw['message']['content'];(d/'selection.message.content.raw.txt').write_text(content);obj=json.loads(content);q=obj.get('selectedQuote');rank=inp['candidateQuotes'].index(q)+1 if q in inp['candidateQuotes'] else None
  spans=[[i,i+len(q)] for i in range(len(inp['quote'])) if q and inp['quote'].startswith(q,i)] if isinstance(q,str) else []
  valid=set(obj)=={'mentionId','selectedQuote'} and obj['mentionId']==gold['mentionId'] and rank is not None
  ev.update(actualResponse=obj,selectedQuote=q,selectedSpanOccurrences=spans,selectedIndexOneBased=rank,selectedFromCandidates=rank is not None,normalCompletion=raw.get('done') is True and raw.get('done_reason')=='stop',expectedQuote=gold['selectedQuote'],expectedSpan=gold['modifierSpan'])
  ev['pass']=r.returncode==0 and r.stdout=='200' and valid and ev['normalCompletion'] and q==gold['selectedQuote'] and spans==[gold['modifierSpan']]
 except Exception as e: ev['error']=str(e)
 save(d/'evaluation.json',ev);results[t]=ev;print(t,json.dumps(ev,ensure_ascii=False),flush=True)
save(O/'summary.json',{'results':results,'bothPass':all(r['pass'] for r in results.values()),'scope':'候補からの選択のみ。追加試行なし。自由抽出は評価しない。'})
save(O/'preservation.json',{'previousEvidenceUnchanged':all(sha(pathlib.Path(p))==h for p,h in oldhash.items()),'trackedDiffUnchanged':before==subprocess.check_output(['git','diff','HEAD']),'headUnchanged':head==subprocess.check_output(['git','rev-parse','HEAD'])})

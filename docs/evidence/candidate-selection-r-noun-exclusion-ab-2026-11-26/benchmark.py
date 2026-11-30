import pathlib,json,subprocess,hashlib,time,datetime
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('candidate-selection-new-four-parallel-two-2026-11-26')
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
baseline={'head':subprocess.check_output(['git','rev-parse','HEAD']).decode(),'diff':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'sourceHashes':{str(f):sha(f) for f in P.rglob('*') if f.is_file()}};save(O/'baseline.json',baseline)
previous=read(P/'temporary-launch.json');current=read(O/'temporary-launch.json');assert previous['binarySha256']==current['binarySha256'] and previous['processOnlyEnvironmentOverrides']==current['processOnlyEnvironmentOverrides']
gold=read(O/'expected.PRIVATE.json');results={}
for name in ['control','modified']:
 d=O/name;d.mkdir();req=O/'requests'/f'{name}.json';(d/'request.json').write_bytes(req.read_bytes());save(d/'attempt.json',{'attempt':1,'time':datetime.datetime.now(datetime.timezone.utc).isoformat()})
 start=time.perf_counter();r=subprocess.run(['curl','-sS','--connect-timeout','5','--max-time','180','-D',str(d/'headers.txt'),'-o',str(d/'response.raw.json'),'-w','%{http_code}','-H','Content-Type: application/json','--data-binary','@'+str(req),'http://127.0.0.1:11435/api/chat'],capture_output=True,text=True);elapsed=time.perf_counter()-start;(d/'stderr.txt').write_text(r.stderr);save(d/'transport.json',{'curlExit':r.returncode,'httpStatus':r.stdout,'wallSeconds':elapsed})
 raw=read(d/'response.raw.json');text=raw['message']['content'];(d/'content.raw.txt').write_text(text);obj=json.loads(text);inp=json.loads(read(req)['messages'][1]['content']);q=obj.get('selectedQuote');spans=[[i,i+len(q)] for i in range(len(inp['quote'])) if q and inp['quote'].startswith(q,i)] if isinstance(q,str) else [];rank=inp['candidateQuotes'].index(q)+1 if q in inp['candidateQuotes'] else None
 valid=isinstance(obj,dict) and set(obj)=={'mentionId','selectedQuote'} and obj['mentionId']==inp['selectionTargetId'] and rank is not None;normal=r.returncode==0 and r.stdout=='200' and raw.get('done') is True and raw.get('done_reason')=='stop' and raw.get('eval_count',512)<512
 ev={'selectedQuote':q,'spans':spans,'candidateRank':rank,'schemaIdentityCandidateValid':valid,'normalComplete':normal,'pass':valid and normal and q==gold['quote'] and spans==[gold['span']]};save(d/'evaluation.json',ev);results[name]=ev;print(name,json.dumps(ev,ensure_ascii=False),flush=True)
if not results['control']['pass'] and results['modified']['pass']:conclusion='Rの1組で改善を観測した。'
elif results['control']['pass'] and results['modified']['pass']:conclusion='対照で誤選択が再現せず、追加の効果は判定保留。'
else:conclusion='Rの今回の1組では改善を確認できなかった。'
save(O/'summary.json',{'results':results,'conclusion':conclusion,'scope':'固定候補からの選択、各1回のみ。'})
save(O/'preservation.json',{'headUnchanged':baseline['head']==subprocess.check_output(['git','rev-parse','HEAD']).decode(),'trackedDiffUnchanged':baseline['diff']==hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'previousEvidenceUnchanged':all(sha(pathlib.Path(f))==h for f,h in baseline['sourceHashes'].items())})

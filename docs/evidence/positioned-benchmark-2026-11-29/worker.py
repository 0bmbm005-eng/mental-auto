"""Fixed requests; 2 warmups plus 3 rounds per mode. No gold read and no retries."""
import json,time,urllib.request,datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parent
plan=json.loads((ROOT/'plan.json').read_text());requests=json.loads((ROOT/'requests.json').read_text())
(ROOT/'responses').mkdir()
def call(name,case):
    started=time.perf_counter();utc=datetime.datetime.now(datetime.timezone.utc).isoformat()
    data=json.dumps(requests[case],ensure_ascii=False,separators=(',',':')).encode()
    req=urllib.request.Request(plan['endpoint'],data=data,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=plan['timeoutSeconds']) as response:raw=response.read()
    (ROOT/'responses'/(name+'.response.json')).write_bytes(raw)
    (ROOT/'responses'/(name+'.meta.json')).write_text(json.dumps(dict(caseId=case,sentUTC=utc,receivedUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),elapsedSeconds=time.perf_counter()-started)))
    return name
cases=plan['order']
for i,case in enumerate(cases):call('warmup-'+str(i),case)
rounds=[]
for i,concurrency in enumerate(plan['schedule']):
    start=time.perf_counter();jobs=[(f'round-{i}-{case}',case) for case in cases]
    with ThreadPoolExecutor(max_workers=concurrency) as pool:files=list(pool.map(lambda job:call(*job),jobs))
    rounds.append(dict(index=i,concurrency=concurrency,elapsedSeconds=time.perf_counter()-start,files=files))
    (ROOT/'rounds.json').write_text(json.dumps(rounds,indent=2)+'\n')
    print('round',i,'concurrency',concurrency,'seconds',round(rounds[-1]['elapsedSeconds'],3),flush=True)

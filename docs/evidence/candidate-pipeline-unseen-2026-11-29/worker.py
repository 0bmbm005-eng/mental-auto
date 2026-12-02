"""Fixed serial HTTP pass. No expected-answer file read; no automatic retry."""
import datetime,hashlib,json,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def save(n,v):(ROOT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n")
plan=json.loads((ROOT/"plan.json").read_text());requests=json.loads((ROOT/"requests.json").read_text())
assert not (ROOT/"responses").exists(),"Do not rerun model trials"
(ROOT/"responses").mkdir()
completed=[]
for case in plan["order"]:
    body=json.dumps(requests[case],ensure_ascii=False,separators=(",",":" )).encode("utf-8")
    started=time.perf_counter();sent=datetime.datetime.now(datetime.timezone.utc).isoformat()
    metadata={"caseId":case,"sentAtUTC":sent,"requestSha256":hashlib.sha256(body).hexdigest()}
    (ROOT/"responses"/(case+".request-wire.json")).write_bytes(body)
    save("progress.json",{"completed":completed,"current":case,"sentAtUTC":sent,"planned":12})
    try:
        req=urllib.request.Request(plan["endpoint"],data=body,headers={"Content-Type":"application/json"},method="POST")
        with urllib.request.urlopen(req,timeout=plan["timeoutSeconds"]) as response:
            raw=response.read();status=response.status
        (ROOT/"responses"/(case+".response.raw.json")).write_bytes(raw)
        metadata.update(httpStatus=status,receivedAtUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),elapsedSeconds=time.perf_counter()-started,transportComplete=True)
    except Exception as error:
        metadata.update(transportComplete=False,error=repr(error),elapsedSeconds=time.perf_counter()-started)
        (ROOT/"responses"/(case+".metadata.json")).write_text(json.dumps(metadata,indent=2)+"\n")
        raise
    (ROOT/"responses"/(case+".metadata.json")).write_text(json.dumps(metadata,indent=2)+"\n")
    completed.append(case)
    save("progress.json",{"completed":completed,"current":None,"planned":12})
    print("received",case,len(completed),"/12",round(metadata["elapsedSeconds"],3),flush=True)
save("worker-complete.json",{"received":len(completed),"order":completed,"automaticRetries":0})

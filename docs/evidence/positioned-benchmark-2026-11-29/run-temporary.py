"""Run one frozen serial model pass on an owned temporary Ollama process."""
import datetime,hashlib,json,os,signal,socket,subprocess,sys,threading,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
B=Path("/Applications/Ollama.app/Contents/Resources/ollama")
def save(n,v):(ROOT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n")
def get(port,path):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}"+path,timeout=5) as r:return r.read()
plan=json.loads((ROOT/"plan.json").read_text())
freeze=json.loads((ROOT/"pre-run-freeze.json").read_text())
assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in freeze["files"].items())
assert not (ROOT/"temporary-server.pid.json").exists(),"Never rerun"
assert hashlib.sha256(B.read_bytes()).hexdigest()==plan["expectedBinarySha256"],"Ollama binary mismatch"
before=get(11434,"/api/version");normal=json.loads(before)
assert normal["version"]==plan["expectedOllamaVersion"]
(ROOT/"usual-version-before.raw.json").write_bytes(before)
(ROOT/"usual-ps-before.raw.json").write_bytes(get(11434,"/api/ps"))
probe=socket.socket();probe.bind(("127.0.0.1",plan["port"]));probe.close()
env=os.environ.copy();env.update(plan["serverOverrides"])
save("temporary-launch.json",{"binary":str(B),"binarySha256":hashlib.sha256(B.read_bytes()).hexdigest(),
    "argv":[str(B),"serve"],"processOnlyEnvironmentOverrides":plan["serverOverrides"]})
server=subprocess.Popen([str(B),"serve"],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
save("temporary-server.pid.json",{"pid":server.pid,"processGroup":server.pid,"startedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat()})
def pump():
    with (ROOT/"temporary-server.raw.log").open("wb") as raw,(ROOT/"temporary-server.timestamped.log").open("w") as stamped:
        for line in iter(server.stdout.readline,b""):
            raw.write(line);raw.flush();stamped.write(datetime.datetime.now(datetime.timezone.utc).isoformat()+" "+line.decode(errors="replace"));stamped.flush()
thread=threading.Thread(target=pump,daemon=True);thread.start()
try:
    for _ in range(100):
        if server.poll() is not None:raise RuntimeError("Temporary Ollama exited")
        try:version=get(plan["port"],"/api/version");break
        except Exception:time.sleep(.1)
    else:raise RuntimeError("Temporary server startup timeout")
    (ROOT/"temporary-version.raw.json").write_bytes(version)
    assert json.loads(version)==normal
    tags=get(plan["port"],"/api/tags");(ROOT/"temporary-tags.raw.json").write_bytes(tags)
    requests=json.loads((ROOT/"requests.json").read_text());modelName=next(iter(requests.values()))["model"]
    model=next(m for m in json.loads(tags)["models"] if m["name"]==modelName)
    assert model["digest"]==plan["expectedModelDigest"],"Model digest mismatch"
    save("preflight.json",{"version":normal["version"],"model":modelName,"digest":model["digest"],"frozenFilesVerified":True})
    code=subprocess.call([sys.executable,str(ROOT/"worker.py")])
    assert code==0,f"Worker failed: {code}"
finally:
    if server.poll() is None:os.killpg(server.pid,signal.SIGTERM)
    try:server.wait(timeout=15)
    except subprocess.TimeoutExpired:os.killpg(server.pid,signal.SIGKILL);server.wait(timeout=5)
    thread.join(timeout=3)
    try:get(plan["port"],"/api/version");closed=False
    except Exception:closed=True
    try:
        after=get(11434,"/api/version");(ROOT/"usual-version-after.raw.json").write_bytes(after)
        available=True;unchanged=json.loads(after)==normal
        (ROOT/"usual-ps-after.raw.json").write_bytes(get(11434,"/api/ps"))
    except Exception:available=False;unchanged=False
    save("cleanup.json",{"temporaryProcessExit":server.returncode,"temporaryPortClosed":closed,
        "usualServerAvailable":available,"usualVersionUnchanged":unchanged,"normalServerSettingsModified":False,
        "finishedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat()})
    print("temporary server stopped",flush=True)

import pathlib,subprocess,os,json,time,socket,signal,threading,datetime,hashlib
O=pathlib.Path(__file__).resolve().parent
B='/Applications/Ollama.app/Contents/Resources/ollama'
def save(name,obj):(O/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def get(port,path):
 r=subprocess.run(['curl','-sS','--connect-timeout','1','--max-time','5',f'http://127.0.0.1:{port}'+path],capture_output=True);return r
assert not (O/'temporary-server.pid.json').exists(),'Do not rerun'
full=O.with_name('candidate-selection-direct-adjacency-fallback-full-2026-11-28')
fresh=O.with_name('candidate-selection-routed-direct-unseen-twenty-2026-11-28')
assert json.loads((full/'completion-audit.json').read_text())['allFullRegressionRequirementsMet'],'Full regression audit not met'
assert json.loads((fresh/'summary.json').read_text())['eligibleForTiming'],'Unseen 20-case gate not met'
assert json.loads((fresh/'completion-audit.json').read_text())['allTwentyRequirementsMet'],'Unseen response audit not met'
assert hashlib.sha256(pathlib.Path(B).read_bytes()).hexdigest()==json.loads((full/'temporary-launch.json').read_text())['binarySha256'],'Ollama binary changed'
version=get(11434,'/api/version');assert version.returncode==0;prior=json.loads(version.stdout);assert prior['version']=='0.40.18'
(O/'usual-version-before.raw.json').write_bytes(version.stdout);(O/'usual-ps-before.raw.json').write_bytes(get(11434,'/api/ps').stdout)
probe=socket.socket();probe.bind(('127.0.0.1',11435));probe.close()
env=os.environ.copy();env.update(OLLAMA_HOST='127.0.0.1:11435',OLLAMA_NUM_PARALLEL='2',OLLAMA_CONTEXT_LENGTH='32768',OLLAMA_DEBUG='1',OLLAMA_NOPRUNE='1',OLLAMA_MAX_LOADED_MODELS='1')
save('temporary-launch.json',{'binary':B,'binarySha256':hashlib.sha256(pathlib.Path(B).read_bytes()).hexdigest(),'argv':[B,'serve'],'processOnlyEnvironmentOverrides':{k:env[k] for k in ['OLLAMA_HOST','OLLAMA_NUM_PARALLEL','OLLAMA_CONTEXT_LENGTH','OLLAMA_DEBUG','OLLAMA_NOPRUNE','OLLAMA_MAX_LOADED_MODELS']},'previousVersion':prior['version'],'docs':'https://github.com/ollama/ollama/blob/main/envconfig/config.go'})
server=subprocess.Popen([B,'serve'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
save('temporary-server.pid.json',{'pid':server.pid,'processGroup':server.pid,'startedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()})
def pump():
 with (O/'temporary-server.raw.log').open('wb') as raw,(O/'temporary-server.timestamped.log').open('w') as stamped:
  for line in iter(server.stdout.readline,b''):
   raw.write(line);raw.flush();stamped.write(datetime.datetime.now(datetime.timezone.utc).isoformat()+' '+line.decode(errors='replace'));stamped.flush()
t=threading.Thread(target=pump,daemon=True);t.start()
try:
 for _ in range(100):
  if server.poll() is not None:raise RuntimeError('temporary server exited')
  r=get(11435,'/api/version')
  if r.returncode==0:break
  time.sleep(.1)
 else:raise RuntimeError('server startup timeout')
 (O/'temporary-version.raw.json').write_bytes(r.stdout);assert json.loads(r.stdout)==prior
 # Read-only model verification against previous digest before generating.
 tags=get(11435,'/api/tags');(O/'temporary-tags.raw.json').write_bytes(tags.stdout);models=json.loads(tags.stdout)['models'];name=json.loads((O/'requests.json').read_text())[next(iter(json.loads((O/'requests.json').read_text())))]['model'];model=next(m for m in models if m['name']==name)
 expectedDigest=json.loads((O/'expected-models.json').read_text())[name];assert model['digest']==expectedDigest
 expectedModels=json.loads((O/'expected-models.json').read_text());assert all(any(m['name']==n and m['digest']==h for m in models) for n,h in expectedModels.items()),'Installed model digest mismatch'
 save('version-model-preflight.json',{'sameVersion':True,'version':prior['version'],'sameModelDigest':True,'digest':model['digest']})
 code=subprocess.call(['node',str(O/'benchmark.mjs')]);assert code==0,f'benchmark exit {code}'
finally:
 try:os.killpg(server.pid,signal.SIGTERM)
 except ProcessLookupError:pass
 try:server.wait(timeout=15)
 except subprocess.TimeoutExpired:os.killpg(server.pid,signal.SIGKILL);server.wait(timeout=5)
 t.join(timeout=3)
 r=get(11435,'/api/version');usual=get(11434,'/api/version');(O/'usual-version-after.raw.json').write_bytes(usual.stdout);(O/'usual-ps-after.raw.json').write_bytes(get(11434,'/api/ps').stdout)
 save('cleanup.json',{'temporaryProcessExit':server.returncode,'temporaryPortClosed':r.returncode!=0,'usualServerAvailable':usual.returncode==0,'usualVersionUnchanged':usual.returncode==0 and json.loads(usual.stdout)==prior,'normalServerSettingsModified':False,'finishedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()})
 print('temporary server stopped',flush=True)

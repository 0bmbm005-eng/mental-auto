import pathlib,json
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('candidate-selection-single-concurrency-two-2026-11-26')
(O/'requests').mkdir()
for f in (P/'requests').glob('*.json'):(O/'requests'/f.name).write_bytes(f.read_bytes())
for name in ['expected.PRIVATE.json','request-verification.json']:(O/name).write_bytes((P/name).read_bytes())
s=(P/'benchmark.py').read_text();start=s.index('def server_snapshot');end=s.index('def score(')
replacement='''def server_snapshot(label):
 r=subprocess.run(['curl','-sS','--max-time','15','http://127.0.0.1:11435/api/ps'],capture_output=True);assert r.returncode==0,r.stderr
 (O/f'model-runtime-{label}.raw.json').write_bytes(r.stdout)
 models=json.loads(r.stdout)['models'];return next((m for m in models if m['name']==reqs['I']['model']),None)
context=32768
save(O/'plan.json',{'warmup':['A','B'],'measuredOrder':[['A','B'],['B','A'],['A','B']],'A':'L→M→V→I sequential','B':'LM concurrent then VI concurrent, all distinct single requests','temporaryEndpoint':'127.0.0.1:11435','parallelSetting':2,'contextPerSlot':context,'settings':{k:reqs['I'][k] for k in ['model','options','think','stream']},'internalParallel':'要ログ確認。設定値とは独立判定。'})
'''
s=s[:start]+replacement+s[end:];s=s.replace('http://127.0.0.1:11434/api/chat','http://127.0.0.1:11435/api/chat')
# Capture server log boundaries around every set without modifying request bodies.
s=s.replace("d=O/label/mode;times={};scores={};overlaps=[]","d=O/label/mode;times={};scores={};overlaps=[];logStart=(O/'temporary-server.raw.log').stat().st_size")
s=s.replace("save(d/'evaluation.json',result);print", "result['serverLogByteRange']=[logStart,(O/'temporary-server.raw.log').stat().st_size];save(d/'evaluation.json',result);print")
s=s.replace("server_snapshot('after');save", "server_snapshot('after');save")
(O/'benchmark.py').write_text(s)
# Preserve evidence of the usual server's version from its existing startup log.
log=pathlib.Path.home()/'.ollama/logs/server.log';lines=[l for l in log.read_text().splitlines() if 'Listening on 127.0.0.1:11434' in l];(O/'usual-server-version-evidence.txt').write_text('\n'.join(lines)+'\n')
print('本文は前回単件からバイト単位で保持。一時サーバー専用endpointへ接続。')

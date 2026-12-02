from pathlib import Path
import json,hashlib,re
O=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def sec(t):
 h,m,s=map(float,t.split(':'));return h*3600+m*60+s
s=read(O/'summary.json');assert all(read(O/'preservation.json').values());checks=[read(p) for p in O.rglob('completion-check.json')];assert len(checks)==32 and all(c['notTruncated'] for c in checks)
traceEvidence=[];failure=[];sets=[]
for label in ['warmup','set-1','set-2','set-3']:
 for mode in ['A','B']:
  e=read(O/label/mode/'evaluation.json');sets.append(e)
  for k in ['L','M','V','I']:assert (O/label/mode/k/'request.json').read_bytes()==(O/'requests'/f'A-{k}.json').read_bytes()
  if mode=='B':
   for pair in [['L','M'],['V','I']]:
    times={}
    for k in pair:
     trace=(O/label/mode/k/'curl.trace.txt').read_text();send=re.findall(r'^(\d\d:\d\d:\d\d\.\d+) => Send data',trace,re.M);recv=re.findall(r'^(\d\d:\d\d:\d\d\.\d+) <= Recv data',trace,re.M);assert send and recv;times[k]={'sendLocalTime':send[0],'receiveLocalTime':recv[-1]}
    overlap=min(sec(t['receiveLocalTime']) for t in times.values())-max(sec(t['sendLocalTime']) for t in times.values());assert overlap>0;traceEvidence.append({'set':label,'pair':pair,'traceTimes':times,'networkSendToReceiveOverlapSeconds':overlap})
  if label!='warmup':
   for k,c in e['cases'].items():
    if not c['pass']:failure.append({'set':label,'method':mode,'caseId':k,**c})
save(O/'trace-overlap-verification.json',traceEvidence);save(O/'failures.json',failure)
before=read(O/'server-settings-before.json');after=read(O/'server-settings-after.json');stable=before['launchctlSelectedSettings']==after['launchctlSelectedSettings'] and before['model']['digest']==after['model']['digest'] and before['model']['context_length']==after['model']['context_length'];assert stable
save(O/'verification.json',{'all32ResponsesNormalAndNotTruncated':True,'allRequestsMatchSavedBytes':True,'all8ConcurrentPairsHaveNetworkTraceOverlap':True,'selectedServerSettingsAndModelStable':stable,'noServerConfigurationChanges':True,'internalParallelism':'ログにn_seq_max=1を確認。内部同時生成は確認できず。クライアントHTTP重複だけを実証。'})
lines=['単件リクエスト：直列Aと2件並行B','AGENTS.md、前回batch-two REPORT・単件本文・採点基準を確認。A/Bの本文は保存済み本文とバイト単位で一致。モデル・生成設定・Schema変更なし。','両方式L/M→V/I。A=4件直列、B=LM各単件同時送信・両完了後VI各単件同時送信。ウォームアップ各方式4件を除外。測定順A→B、B→A、A→B。','時間は最初のcurl起動直前から最後の応答受信プロセス完了確認直後まで。2msポーリング、通信・子プロセス起動・呼び出し間の短い保存処理を含む。','']
for mode in ['A','B']:
 r=s[mode];lines.append(f"{mode}: {r['passCount']}/12合格、各回秒={r['setSeconds']}、中央値={r['medianSeconds']:.6f}秒、レンジ={r['rangeSeconds']:.6f}秒")
lines+=[f"中央値の差（A−B）={s['medianSavingSeconds']:.6f}秒、短縮率={s['medianSavingPercent']:.3f}%、方式内最大ばらつき={s['maxWithinMethodRangeSeconds']:.6f}秒。",'今回の固定4ケースで2件並行を採用候補とする。' if s['concurrencyAdoptionCandidate'] else '今回の採用候補条件は未達。','']
for n in range(1,4):
 for mode in ['A','B']:
  e=read(O/f'set-{n}'/mode/'evaluation.json');lines.append(f'セット{n} {mode}')
  for k in ['L','M','V','I']:
   c=e['cases'][k];lines.append(f"{k}: {c['selectedQuote']} {c['spans']} 候補{c['candidateRank']}位 合否={c['pass']}")
lines+=['','B全8組（ウォームアップ含む）のHTTP本文送信〜応答受信区間の重複をcurl traceで確認。全ケースの送信/完了UTC・単調時計時刻を保存。セット間は重ねていない。','Ollamaのサーバー設定変更・再起動なし。前後の選択設定・digest・実行context一致。ログにn_seq_max=1。内部での並列生成は確認できない。HTTP重複と内部同時生成は別の事実。','全32応答が正常stop・コンテキスト長以内・出力上限未満。期待値は採点専用。キャッシュはリセットせず。','既存追跡差分・HEAD・元証拠保持。本体変更、commit/pushなし。']
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');save(O/'manifest-sha256.json',{str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json'});print(s);print('trace pairs',len(traceEvidence),'failures',len(failure))

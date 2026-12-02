import pathlib,json,hashlib,re
p=pathlib.Path(__file__).resolve().parent;b=p.parent
def load(d,f):return json.loads((d/f).read_text())
s=load(p,'summary.json');rows=load(p,'results.json');cleanup=load(p,'cleanup.json');full=b/'candidate-selection-direct-adjacency-fallback-full-2026-11-28';timing=b/'candidate-selection-routed-direct-twenty-concurrency-two-2026-11-28'
checks={}
checks['fullRegressionAuditPassed']=load(full,'completion-audit.json')['allFullRegressionRequirementsMet']
checks['allTwentyPassed']=s['conditions']==s['pass']==20 and not s['failed'] and len(rows)==20
checks['preflightVerified']=load(p,'preflight.json')['allVerified'] and load(p,'preflight.json')['cases']==20
checks['allResponseArtifactsVerified']=len(load(p,'artifact-verification.json'))==20 and all(x['verified'] for x in load(p,'artifact-verification.json'))
checks['originalInputAndGoldHashesUnchanged']=all(hashlib.sha256((p/f).read_bytes()).hexdigest()==h for f,h in load(p,'frozen-input-hashes.json').items())
checks['executionArtifactsUnchanged']=all(hashlib.sha256((p/f).read_bytes()).hexdigest()==h for f,h in load(p,'frozen-hashes.json').items())
checks['twentyDistinctSourceIds']=len({x['caseId'] for x in rows})==20
checks['nextTimingPrimaryRequestsAlreadyIdentical']=(p/'requests.json').read_bytes()==(timing/'requests.json').read_bytes()
checks['nextTimingRoleRequestsAlreadyIdentical']=(p/'fallback-requests.json').read_bytes()==(timing/'fallback-requests.json').read_bytes()
checks['binarySameAsFullRegression']=load(p,'temporary-launch.json')['binarySha256']==load(full,'temporary-launch.json')['binarySha256']
v=load(p,'version-model-preflight.json');checks['versionAndModelVerified']=v['sameVersion'] and v['sameModelDigest'] and v['version']=='0.40.18'
chatResponses=len(re.findall(r'\[GIN\].*\bPOST\s+"/api/chat"',(p/'temporary-server.timestamped.log').read_text()));declared=sum(x['requestsSent'] for x in rows)
checks['httpCountMatchesServerLog']=chatResponses==declared==s['httpRequests']
checks['noRetries']=all(x['requestsSent']==1+int(x['usedFallback']) for x in rows)
checks['temporaryServerStopped']=cleanup['temporaryPortClosed'] and cleanup['temporaryProcessExit'] is not None
checks['normalServerPreserved']=cleanup['usualServerAvailable'] and cleanup['usualVersionUnchanged'] and not cleanup['normalServerSettingsModified']
out={'phase':'unseen-twenty-only','checks':checks,'allTwentyRequirementsMet':all(checks.values()),'conditions':len(rows),'httpRequests':declared,'serverChatResponsesObserved':chatResponses,'eligibleForTiming':all(checks.values()),'timingStillRequired':True,'adopted':False}
(p/'completion-audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
assert out['allTwentyRequirementsMet'],checks
print(json.dumps(out,ensure_ascii=False))

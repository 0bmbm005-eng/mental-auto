import pathlib,json,hashlib,re
p=pathlib.Path(__file__).resolve().parent;b=p.parent
def load(d,f):return json.loads((d/f).read_text())
summary=load(p,'summary.json');rows=load(p,'results.json');cleanup=load(p,'cleanup.json');checks={}
checks['all66ConditionsPassed']=summary['plannedConditions']==summary['executedConditions']==summary['pass']==66 and summary['unrun']==0 and not summary['failed']
checks['allResponseArtifactsVerified']=len(load(p,'artifact-verification.json'))==66 and all(x['verified'] for x in load(p,'artifact-verification.json'))
direct=b/'candidate-selection-fourteen-thinking-direct-full-regression-2026-11-28';role=b/'candidate-selection-fourteen-thinking-full-regression-2026-11-28'
checks['primaryRequestsUnchanged']=(p/'requests.json').read_bytes()==(direct/'requests.json').read_bytes()
checks['roleRequestsUnchanged']=(p/'fallback-requests.json').read_bytes()==(role/'requests.json').read_bytes()
checks['expectationsUnchanged']=(p/'expected.PRIVATE.json').read_bytes()==(direct/'expected.PRIVATE.json').read_bytes()
checks['provenanceUnchanged']=(p/'provenance.json').read_bytes()==(direct/'provenance.json').read_bytes()
checks['frozenArtifactsUnchanged']=all(hashlib.sha256((p/f).read_bytes()).hexdigest()==h for f,h in load(p,'frozen-hashes.json').items())
checks['binaryMatchesPreviousVersionBuild']=load(p,'temporary-launch.json')['binarySha256']==load(role,'temporary-launch.json')['binarySha256']
preflight=load(p,'version-model-preflight.json');checks['versionAndModelVerified']=preflight['sameVersion'] and preflight['sameModelDigest'] and preflight['version']=='0.40.18'
logs=(p/'temporary-server.timestamped.log').read_text();chatResponses=len(re.findall(r'\[GIN\].*\bPOST\s+"/api/chat"',logs));declared=sum(x['requestsSent'] for x in rows)
checks['httpRequestCountMatchesServerLog']=chatResponses==declared==summary['httpRequests']
checks['noRetryAndOnlyPositionMismatchFallback']=all(x['requestsSent']==1+int(x['usedFallback']) and load(p,x['variant']+'/trigger.json')['fallbackTriggered']==x['usedFallback'] and load(p,x['variant']+'/trigger.json')['usesExpectedAnswer'] is False for x in rows)
checks['temporaryServerStopped']=cleanup['temporaryPortClosed'] and cleanup['temporaryProcessExit'] is not None
checks['normalServerPreserved']=cleanup['usualServerAvailable'] and cleanup['usualVersionUnchanged'] and cleanup['normalServerSettingsModified'] is False
result={'phase':'full-regression-only','checks':checks,'allFullRegressionRequirementsMet':all(checks.values()),'conditions':len(rows),'httpRequests':declared,'serverChatResponsesObserved':chatResponses,'fallbackCount':sum(x['usedFallback'] for x in rows),'unseenAndTimingStillRequired':True,'adopted':False}
(p/'completion-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
assert result['allFullRegressionRequirementsMet'],checks
print(json.dumps(result,ensure_ascii=False))

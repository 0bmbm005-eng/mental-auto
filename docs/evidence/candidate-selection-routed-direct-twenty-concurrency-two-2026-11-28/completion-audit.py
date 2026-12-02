import pathlib,json,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent
def load(d,f):return json.loads((d/f).read_text())
summary=load(p,'summary.json');fresh=b/'candidate-selection-routed-direct-unseen-twenty-2026-11-28';full=b/'candidate-selection-direct-adjacency-fallback-full-2026-11-28'
checks={}
checks['fullRegressionPassedAndAudited']=load(full,'completion-audit.json')['allFullRegressionRequirementsMet']
checks['unseenTwentyPassedAndAudited']=load(fresh,'completion-audit.json')['allTwentyRequirementsMet']
checks['allPlannedRunsComplete']=summary['allPlannedRunsComplete']
verified=load(p,'verification.json') if (p/'verification.json').exists() else []
checks['all160CaseRecordsVerified']=len(verified)==160 and all(x['verified'] for x in verified)
checks['primaryRequestBodiesUnchanged']=(p/'requests.json').read_bytes()==(fresh/'requests.json').read_bytes()
checks['roleRequestBodiesUnchanged']=(p/'fallback-requests.json').read_bytes()==(fresh/'fallback-requests.json').read_bytes()
checks['expectationsUnchanged']=(p/'expected.PRIVATE.json').read_bytes()==(fresh/'expected-for-run.PRIVATE.json').read_bytes()
checks['frozenExecutionArtifactsUnchanged']=all(hashlib.sha256((p/f).read_bytes()).hexdigest()==h for f,h in load(p,'frozen-hashes.json').items())
dependency=load(p,'execution-dependencies.json');environment=load(p,'execution-environment.json')
checks['validationModuleArchived']=hashlib.sha256((p/'validation-module.snapshot.mjs').read_bytes()).hexdigest()==dependency['validationModuleSha256']==environment['validationModuleSha256']
checks['nodeVersionPreserved']=dependency['nodeVersion']==environment['nodeVersion']
launch=load(p,'temporary-launch.json');checks['sameOllamaBinary']=launch['binarySha256']==load(full,'temporary-launch.json')['binarySha256']
preflight=load(p,'version-model-preflight.json');checks['sameVersionAndModel']=preflight['sameVersion'] and preflight['sameModelDigest'] and preflight['version']=='0.40.18'
env=launch['processOnlyEnvironmentOverrides'];checks['serverSettingsFixed']=all(env[k]==v for k,v in {'OLLAMA_HOST':'127.0.0.1:11435','OLLAMA_NUM_PARALLEL':'2','OLLAMA_CONTEXT_LENGTH':'32768','OLLAMA_MAX_LOADED_MODELS':'1'}.items())
cleanup=load(p,'cleanup.json');checks['temporaryServerStopped']=cleanup['temporaryPortClosed'] and cleanup['temporaryProcessExit'] is not None
checks['normalServerPreserved']=cleanup['usualServerAvailable'] and cleanup['usualVersionUnchanged'] and cleanup['normalServerSettingsModified'] is False
audit={'phase':'timing-experiment','checks':checks,'experimentCompleteAndAudited':all(checks.values()),'precisionMaintainedInBothMeasuredMethods':all(summary.get(m,{}).get('pass')==60 for m in ['A','B']),'adoptionCandidate':summary.get('adoptionCandidate',False),'adopted':False}
(p/'completion-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n');assert audit['experimentCompleteAndAudited'],checks
print(json.dumps(audit,ensure_ascii=False))

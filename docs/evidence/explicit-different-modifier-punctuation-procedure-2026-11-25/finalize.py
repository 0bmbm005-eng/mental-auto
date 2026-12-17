# -*- coding: utf-8 -*-
import pathlib,json,hashlib,subprocess,sys
sys.dont_write_bytecode=True
from common import ROOT,read,save,evaluate,validation
O=ROOT;plan=read(O/'plan.json');frozen=read(O/'frozen-expectation-hashes.json');frozen_ok=all(hashlib.sha256((O/'cases'/c/'expected.PRIVATE.json').read_bytes()).hexdigest()==h for c,h in frozen.items());assert frozen_ok
add=read(O/'added-instruction.json')['text'];stage1={};trials={};source={};request_audit={}
for d in (O/'cases').iterdir():source[d.name]=read(d/'source-provenance.json')
for c in plan['stage1Cases']:
 d=O/'cases'/c;gold=read(d/'expected.PRIVATE.json');p=d/'derivation-and-connection.json';b=read(p) if p.exists() else {};cr=b.get('classificationRuntime') or {};actual={x['id']:x['category'] for x in cr.get('classifications') or []};inputdata=read(d/'frozen-design/stage1/public/input.json');expected_ids=[x['id'] for x in inputdata['candidates'] if [x['start'],x['end']] in [e['nounSpan'] for e in gold['occurrences']]];stop=read(d/'stop-reason.json') if (d/'stop-reason.json').exists() else None
 stage1[c]={'classificationPass':cr.get('status')=='ready' and actual==gold['classification'],'actualClassification':actual,'expectedClassification':gold['classification'],'objectIdDerivationPass':b.get('derivationAuditPass') is True and b.get('derivedIds')==expected_ids,'derivedIds':b.get('derivedIds'),'expectedIds':expected_ids,'bridgeReady':b.get('status')=='ready','stop':stop}
 try:(d/'stage1.message.content.raw.txt').write_text(read(d/'stage1.response.raw.json')['message']['content'])
 except Exception:pass
 save(d/'stage1.evaluation.json',stage1[c])
for row in plan['stage2Trials']:
 name=row['trial'];d=O/'trials'/name;p=d/'stage2.sent.request.json';stop=read(d/'stop-reason.json') if (d/'stop-reason.json').exists() else None
 if p.exists():
  r=evaluate(d,row['case']);save(d/'evaluation.json',r);req=read(p);ref=read(O/'cases'/row['case']/'stage2.current.template.json');rest=json.loads(json.dumps(req))
  if row['variant']=='experimental':rest['messages'][0]['content']=rest['messages'][0]['content'].replace('\n'+add,'',1)
  audit={'sameInput':req['messages'][1]==ref['messages'][1],'sameModelSettingsAndSchema':all(req[k]==ref[k] for k in ['model','think','stream','options','format']),'onlyPlannedSystemChange':rest==ref,'noCandidateInputFields':not any(k in json.loads(req['messages'][1]['content']) for k in ['candidateQuotes','selectionTargetId'])};assert all(audit.values());request_audit[name]=audit
  result={'plan':row,'execution':'executed','result':r,'stop':r.get('stop') or stop}
 else:result={'plan':row,'execution':'not-executed','result':None,'stop':stop}
 trials[name]=result
save(O/'stage1-summary.json',stage1);save(O/'trial-summary.json',trials);save(O/'request-audit.json',request_audit)
def label(t):
 r=t['result']
 if r is None:return '未実行'
 if r['mode']=='observation-only':return '観察のみ' if r.get('structuralPass') else '観察・構造不合格'
 return '合格' if r['pass'] is True else '不合格'
def quotes(t):
 r=t['result']
 if r is None:return '—'
 return ' / '.join(x['coreQuote']+str(x['nounSpan'])+' → '+json.dumps(x['actualQuotes'],ensure_ascii=False)+' '+json.dumps(x['actualQuoteOccurrences'],ensure_ascii=False) for x in r['occurrences']) or json.dumps(r.get('actual'),ensure_ascii=False)
def pair(case,variant):return [trials[x['trial']] for x in plan['stage2Trials'] if x['case']==case and x['variant']==variant and x['section']!='conditional-regression']
def compact(t):return {'trial':t['plan']['trial'],'label':label(t),'occurrences':t['result']['occurrences'] if t['result'] else [],'stop':t['stop']}
punctuation={c:[compact(t) for t in pair(c,'current')] for c in ['I','I_prime','M','M_prime']};procedure={c:{'current':[compact(t) for t in pair(c,'current')],'experimental':[compact(t) for t in pair(c,'experimental')]} for c in ['I','L','M','N','O']}
save(O/'punctuation-comparison.json',punctuation);save(O/'procedure-comparison.json',procedure)
# Candidate eligibility is based on all five inputs' full expected noun list, IDs/positions, and complete quotations.
gate=read(O/'regression-gate.json');ledger=read(O/'call-ledger.json') if (O/'call-ledger.json').exists() else [];assert len(ledger)<=29
expected_attempts=sum((O/'cases'/c/'stage1.submission-attempt.json').exists() for c in plan['stage1Cases'])+sum((O/'trials'/row['trial']/'stage2.submission-attempt.json').exists() for row in plan['stage2Trials']);assert expected_attempts==len(ledger)
regression={c:compact(trials[c+'-experimental-regression']) for c in ['E','G','H']};save(O/'regression-summary.json',{'gate':gate,'results':regression})
old=read(O/'previous-evidence-hashes.json');changed=[f for f,h in old.items() if not pathlib.Path(f).exists() or hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()!=h];after={'status':subprocess.check_output(['git','status','--short']).decode(),'diffHash':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'stagedDiffHash':hashlib.sha256(subprocess.check_output(['git','diff','--cached'])).hexdigest(),'head':subprocess.check_output(['git','rev-parse','HEAD']).decode()};save(O/'preservation-after.json',after);before=read(O/'preservation-before.json');preserved=all(before[k]==after[k] for k in ['head','diffHash','stagedDiffHash']);save(O/'preservation-result.json',{'trackedChangesHeadIndexPreserved':preserved,'previousEvidenceUnchanged':not changed,'changedEvidenceFiles':changed,'frozenExpectationsUnchanged':frozen_ok})
lines=['2026-11-25 JST 修飾範囲：読点比較・手順追加自由抽出の限定診断','現行 = 保存済み元の自由抽出。1文追加版・対照例版・候補選択版は現行基準に含めない。','検証版 = 現行systemへの指定手順の追加のみ。model/options/think/stream/format/user内容は同じ入力内で不変。','モデル qwen3.5:9b、think=false、stream=false、temperature=0、seed=42、num_predict=512。digestはmodel-preflight.json参照。','接続5秒・各呼出180秒、再試行0。モデル呼出 '+str(len(ledger))+'/29（計画最大28）。','I/L/Mおよび条件付きE/G/Hは保存済み後段入力。I_prime/M_prime/N/Oは今回の前段応答から導出。','I_prime/M_primeは観察のみ。引用範囲に合否期待値を置かず、検証版の採否に使わない。','全期待値は送信前に固定し採点だけに使用。名詞/修飾範囲はUnicodeコードポイント0始まり半開区間。','今回の本体変更・commit・pushなし。','\n読点比較（現行自由抽出）','入力 | 1回目 | 2回目 | 出所','--- | --- | --- | ---']
for c in ['I','I_prime','M','M_prime']:
 ts=pair(c,'current');lines.append(c+' | '+' | '.join(label(t)+'：'+quotes(t) for t in ts)+' | '+source[c]['type'])
lines+=['\n現行と検証版の差','入力 | 現行の今回実行 | 検証版1回目 | 検証版2回目 | 出所','--- | --- | --- | --- | ---']
for c in ['I','L','M','N','O']:
 current=pair(c,'current');experimental=pair(c,'experimental');lines.append(c+' | '+' ; '.join(label(t)+'：'+quotes(t) for t in current)+' | '+' | '.join(label(t)+'：'+quotes(t) for t in experimental)+' | '+source[c]['type'])
lines+=['\n検証版採否ゲート',json.dumps(gate,ensure_ascii=False,indent=2),'\n回帰結果','入力 | 結果 | 停止理由','--- | --- | ---']
for c in ['E','G','H']:
 t=trials[c+'-experimental-regression'];lines.append(c+' | '+label(t)+'：'+quotes(t)+' | '+str(t['stop']))
lines+=['\n今回の前段採点（修飾期待値とは別）',json.dumps(stage1,ensure_ascii=False,indent=2),'\n停止・未実行一覧',json.dumps({n:t['stop'] for n,t in trials.items() if t['stop'] or t['execution']=='not-executed'},ensure_ascii=False,indent=2)]
if gate['eligible']:
 regpass=all(trials[c+'-experimental-regression']['result'] and trials[c+'-experimental-regression']['result']['pass'] is True for c in ['E','G','H']);conclusion='I/L/M/N/Oの採用条件は成立。回帰は'+('全件合格。限定候補として残せる。' if regpass else '不合格または未実行あり。回帰を含む合格とは扱わない。')
else:conclusion='採用条件を満たさず、検証版を次の候補に残さない。条件に従いE/G/H回帰は実行しない。'
lines+=['\n結論',conclusion,'読点変更のI_prime/M_primeは読みの変化を含む観察比較であり、改善・原因の証明とはしない。対象群・試行数を超えた汎化性能は未確認。','期待した全文範囲を分割引用で欠落/重複なく連続被覆する場合は既存指示に従い同等扱い。詳細は各evaluation.json。','既存追跡変更/HEAD/index保持: '+str(preserved),'既存証拠hash保持: '+str(not changed),'期待値hash保持: '+str(frozen_ok),'各段の生応答・送信JSON・transport・submission-attempt・採点を保存。指示差分はinstructions.diff.txt。']
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');save(O/'conclusion.json',{'eligible':gate['eligible'],'conclusion':conclusion,'modelCalls':len(ledger),'limit':29,'unexecuted':[n for n,t in trials.items() if t['execution']=='not-executed'],'previousEvidencePreserved':not changed,'trackedStatePreserved':preserved});save(O/'manifest-sha256.json',{str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json' and '__pycache__' not in str(p)})
print('CALLS',len(ledger),'GATE',gate['eligible']);print(conclusion)
for c in ['I','I_prime','M','M_prime','L','N','O']:
 for v in ['current','experimental']:
  for t in pair(c,v):print(t['plan']['trial'],label(t),quotes(t))
print('PRESERVED',preserved,not changed,'REPORT',O/'REPORT.txt')

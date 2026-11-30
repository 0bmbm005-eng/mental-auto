# -*- coding: utf-8 -*-
import pathlib,json,hashlib,subprocess,importlib.util,copy
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('explicit-different-cup-il-four-trials-2026-11-25')
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def module(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=module('runtime',O/'M/frozen-design/stage1/runtime.py');add=read(O/'execution-plan.json')['onlyAddedSentence'];expected_hashes=read(O/'frozen-expectation-hashes.json')
assert all(hashlib.sha256((O/t/'expected.PRIVATE.json').read_bytes()).hexdigest()==h for t,h in expected_hashes.items())
results={};lines=['2026-11-25 JST 後段1文追加の限定診断','I/L: 保存済み後段入力を再利用した比較。今回の前段再実行なし。','M: 新規前段1回から共通後段入力を導出し、現行・修正版各1回。','期待値送信前固定。再試行なし。本体変更なし。','追加文: '+add]
for label,path,goldpath in [(t,O/t,O/t/'expected.PRIVATE.json') for t in ['I1','I2','L1','L2']]+[('M-current',O/'M/current',O/'M/expected.PRIVATE.json'),('M-revised',O/'M/revised',O/'M/expected.PRIVATE.json')]:
 gold=read(goldpath);errors=[];details=[];parsed=None;coverage=False;normal=False;connection=False;stop=None;req=None;input_data=None;variant='current' if label=='M-current' else 'revised'
 try:
  req=read(path/'stage2.sent.request.json');input_data=json.loads(req['messages'][1]['content']);mentions=input_data['nounMentions']
  if label.startswith('M'):
   bridge=read(O/'M/derivation-and-connection.json');connection=bridge['status']=='ready' and input_data==bridge['input'];ref=bridge['request']
  else:ref=read(P/label/'stage2.sent.request.json');connection=req['messages'][1]==ref['messages'][1]
  check=copy.deepcopy(req)
  if variant=='revised':check['messages'][0]['content']=check['messages'][0]['content'].replace('\n'+add,'',1)
  instruction_only=check==ref
  raw=m.strict((path/'stage2.response.raw.json').read_text());content=raw['message']['content'];(path/'stage2.message.content.raw.txt').write_text(content);parsed=m.strict(content);schema_errors=m.schema_errors(parsed,req['format']);errors+=schema_errors
  normal=raw.get('done') is True and raw.get('done_reason')=='stop' and read(path/'stage2.transport.json')=={'curlExitCode':0,'httpStatus':'200'}
  maps=parsed.get('mappings',[]);byid={x['mentionId']:x['modifierQuotes'] for x in maps};ids=[x['mentionId'] for x in mentions];coverage=len(maps)==len(ids) and set(byid)==set(ids)
  span_match=len(mentions)==len(gold['occurrences']) and [[x['start'],x['end']] for x in mentions]==[e['nounSpan'] for e in gold['occurrences']]
  distinct=len(set(ids))==len(ids) and len({(x['start'],x['end']) for x in mentions})==len(mentions) and all(input_data['quote'][x['start']:x['end']]==x['coreQuote']=='コップ' for x in mentions)
  for mention,e in zip(mentions,gold['occurrences']):
   quotes=byid.get(mention['mentionId']);actual_ranges=[{'quote':q,'occurrences':[[i,i+len(q)] for i in range(len(input_data['quote'])) if input_data['quote'].startswith(q,i)]} for q in quotes or []]
   match=quotes==e['modifierQuotes'] and [mention['start'],mention['end']]==e['nounSpan']
   details.append({'id':mention['mentionId'],'nounSpan':[mention['start'],mention['end']],'actualQuotes':quotes,'actualRanges':actual_ranges,'expected':e,'pass':match})
  passed=normal and not schema_errors and coverage and span_match and distinct and connection and instruction_only and all(x['pass'] for x in details)
  if not normal:stop={'stage':'stage2','reason':'transport or completion not normal'}
 except Exception as e:
  passed=False;distinct=False;instruction_only=False;errors.append(str(e));stop={'stage':'stage2','reason':str(e)}
 r={'pass':passed,'inputConnectionPass':connection,'onlyIntendedInstructionDiff':instruction_only,'idCoveragePass':coverage,'distinctIdsAndPositionsMaintained':distinct,'normalCompletion':normal,'occurrences':details,'actualResponse':parsed,'errors':errors,'stop':stop};results[label]=r;save(path/'evaluation.json',r)
 lines+=['\n【'+label+'】',json.dumps(r,ensure_ascii=False,indent=2)]
# Stage1 M independently scored, without changing the derived response.
b=read(O/'M/derivation-and-connection.json');cr=b.get('classificationRuntime') or {};g=read(O/'M/expected.PRIVATE.json');actual={r['id']:r['category'] for r in cr.get('classifications') or []};data=read(O/'M/frozen-design/stage1/public/input.json');ids=[r['id'] for r in data['candidates'] if r['surface']=='コップ'];stage1={'classificationPass':cr.get('status')=='ready' and actual==g['classification'],'objectIdDerivationPass':b.get('derivationAuditPass') is True and b.get('derivedIds')==ids,'derivedIds':b.get('derivedIds'),'actualClassification':actual}
try:(O/'M/stage1.message.content.raw.txt').write_text(read(O/'M/stage1.response.raw.json')['message']['content'])
except Exception:pass
save(O/'M/stage1.evaluation.json',stage1)
comparisons={}
for t in ['I1','I2','L1','L2']:
 old=read(P/t/'evaluation.json');new=results[t];comparisons[t]={'comparisonType':'保存済み現行後段入力を使った修正版実行','previousModifierPass':old['modifierPass'],'revisedPass':new['pass'],'previousQuotes':[x['actualModifierQuotes'] for x in old['occurrences']],'revisedQuotes':[x['actualQuotes'] for x in new['occurrences']],'previousAndCurrentPositionsIdentical':[x['nounSpan'] for x in old['occurrences']]==[x['nounSpan'] for x in new['occurrences']]}
a=O/'M/current/stage2.sent.request.json';bpath=O/'M/revised/stage2.sent.request.json';same_m=a.exists() and bpath.exists() and read(a)['messages'][1]==read(bpath)['messages'][1]
comparisons['M']={'sameInputByteIdentical':same_m,'currentPass':results['M-current']['pass'],'revisedPass':results['M-revised']['pass'],'currentQuotes':[x['actualQuotes'] for x in results['M-current']['occurrences']],'revisedQuotes':[x['actualQuotes'] for x in results['M-revised']['occurrences']],'requiredPhrasePreservedCurrent':any('そのあと' in q for x in results['M-current']['occurrences'] for q in x['actualQuotes'] or []),'requiredPhrasePreservedRevised':any('そのあと' in q for x in results['M-revised']['occurrences'] for q in x['actualQuotes'] or [])}
save(O/'comparison.json',comparisons);save(O/'summary.json',{'stage1M':stage1,'stage2':results})
previous=read(O/'previous-evidence-hashes.json');unchanged=all(pathlib.Path(f).exists() and hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()==h for f,h in previous.items());after={'status':subprocess.check_output(['git','status','--short']).decode(),'diffHash':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'head':subprocess.check_output(['git','rev-parse','HEAD']).decode()};save(O/'preservation-after.json',after);before=read(O/'preservation-before.json');preserved=all(before[k]==after[k] for k in ['head','diffHash']);save(O/'preservation-result.json',{'previousEvidenceUnchanged':unchanged,'trackedChangesAndHeadUnchanged':preserved,'frozenExpectationsUnchanged':True})
lines+=['\nM前段採点',json.dumps(stage1,ensure_ascii=False),'\n保存済み比較・対照比較',json.dumps(comparisons,ensure_ascii=False,indent=2),'既存追跡変更/HEAD保持: '+str(preserved),'基準証拠保持: '+str(unchanged),'モデル・生成設定・Schemaは同一。I/Lは今回前段を実行した接続試験ではなく保存済み後段入力の比較。限定例の結果で汎化性能は未確認。本体変更・commit・pushなし。'];(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');save(O/'manifest-sha256.json',{str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json' and '__pycache__' not in str(p)});print(json.dumps({'stage1M':stage1,'comparisons':comparisons,'preserved':preserved,'previousEvidenceUnchanged':unchanged},ensure_ascii=False,indent=2))

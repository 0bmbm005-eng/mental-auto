import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent
prior=b/'candidate-selection-fourteen-thinking-full-regression-2026-11-28'
local=b/'candidate-selection-fourteen-thinking-direct-six-ab-2026-11-28'
saved=b/'candidate-selection-prefilter-single-ten-ab-2026-11-28'
def load(d,f):return json.loads((d/f).read_text())
def save(f,x):(p/f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
assert not (p/'temporary-server.pid.json').exists()
gate=load(local,'summary.json');assert gate['eligibleForFullRegression'] and gate['directPass']==6
qs=load(prior,'requests.json');templates=load(saved,'requests.json');diff=[];gold=load(prior,'expected.PRIVATE.json')
for k,q in qs.items():
 original=copy.deepcopy(q);inp=json.loads(q['messages'][1]['content']);route='I-single' if any('、' in x for x in inp['candidateQuotes']) else 'A1-single'
 q['messages'][0]=copy.deepcopy(templates[route]['messages'][0]);q['format']=copy.deepcopy(templates[route]['format'])
 q['format']['properties']['selectedQuote']['enum']=inp['candidateQuotes']
 assert original['messages'][1:]==q['messages'][1:]
 a=copy.deepcopy(original);c=copy.deepcopy(q)
 for v in [a,c]:v.pop('format');v['messages']=v['messages'][1:]
 assert a==c
 g=gold[k];assert inp['quote'][g['expectedSpan'][0]:g['expectedSpan'][1]]==g['expectedQuote']
 assert g['expectedQuote'] in inp['candidateQuotes']
 diff.append({'key':k,'changedFields':['messages[0]','format'],'directPromptSource':route,'inputAndSettingsUnchanged':True})
save('requests.json',qs);save('diff-check.json',diff)
for f in ['expected.PRIVATE.json','provenance.json']:(p/f).write_bytes((prior/f).read_bytes())
(p/'expected-models.json').write_bytes((local/'expected-models.json').read_bytes())
s=(prior/'benchmark.mjs').read_text()
s=s.replace("import {selectPrefixRole} from './prefix-role.mjs';import {selectRankedForTarget} from './selection-guard.mjs';",'')
s=s.replace("fs=read('fallback-requests.json'),",'')
start=s.index(' const results=await selectCandidates(');end=s.index('\n const result=',start)
s=s[:start]+" const results=await selectCandidates([request],1,async body=>JSON.stringify(await stage(body,'primary')));"+s[end:]
(p/'benchmark.mjs').write_text(s)
s=(local/'run-temporary.py').read_text();needle="version=get(11434,'/api/version');"
s=s.replace(needle,"gate=json.loads((O.with_name('candidate-selection-fourteen-thinking-direct-six-ab-2026-11-28')/'summary.json').read_text());assert gate['eligibleForFullRegression'] and gate['directPass']==6,'Six-case gate not met'\n"+needle)
(p/'run-temporary.py').write_text(s)
s=(prior/'report.py').read_text().replace('14b思考ON＋役割分類と対になる例文の全回帰','14b思考ON＋固定候補の直接引用選択の全回帰')
(p/'report.py').write_text(s)
(p/'DESIGN.txt').write_text('固定6件の直接選択版6/6・改善J1・退行なしを受けた全回帰。既存66条件の入力/候補文言と順序/prefixComparisons/対象位置/期待値/順序を維持。直接選択のsystemとAPI enum Schemaを6件比較と同じ保存テンプレートから機械生成。候補の読点有無でテンプレートを固定選択。14b thinktrue temperature0 seed42 num_predict4096 streamfalse、240秒制限。最初の不合格で停止、再送なし、未実行は合格に数えない。期待値は採点のみ。66/66時のみ未見20件へ進む。通常設定・本体変更・commit/pushなし、一時11435サーバー停止。\n')
save('frozen-hashes.json',{f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','provenance.json','expected-models.json','diff-check.json','benchmark.mjs','DESIGN.txt']})
print(f'{len(qs)} direct requests frozen; no inference sent')

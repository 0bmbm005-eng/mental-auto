import pathlib,json,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent
direct=b/'candidate-selection-fourteen-thinking-direct-full-regression-2026-11-28'
role=b/'candidate-selection-fourteen-thinking-full-regression-2026-11-28'
audit=b/'candidate-selection-direct-adjacency-routing-audit-2026-11-28'
def load(d,f):return json.loads((d/f).read_text())
def save(f,x):(p/f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
assert not (p/'temporary-server.pid.json').exists()
gate=load(audit,'summary.json');assert gate['routedPass']==7 and not gate['regressed']
for f in ['requests.json','expected.PRIVATE.json','provenance.json','expected-models.json']:(p/f).write_bytes((direct/f).read_bytes())
(p/'fallback-requests.json').write_bytes((role/'requests.json').read_bytes())
for f in ['chains.json','prefix-role.mjs']:(p/f).write_bytes((role/f).read_bytes())
for k,q in load(p,'requests.json').items():
 r=load(p,'fallback-requests.json')[k]
 assert q['messages'][1:]==r['messages'][1:] and q['model']==r['model'] and q['options']==r['options'] and q['think']==r['think']
s=(direct/'benchmark.mjs').read_text().replace("import {selectCandidates}","import {parseSelection,selectCandidates}")
s="import {selectPrefixRole} from './prefix-role.mjs';\n"+s
s=s.replace("const qs=read('requests.json'),","const fs=read('fallback-requests.json'),qs=read('requests.json'),")
needle=" const results=await selectCandidates([request],1,async body=>JSON.stringify(await stage(body,'primary')));"
replacement=""" const results=await selectCandidates([request],1,async body=>{
 const value=await stage(body,'primary');const selected=parseSelection(body,JSON.stringify(value));
 const target=input.nounMentions.find(m=>m.mentionId===input.selectionTargetId);const mismatch=selected.end!==target.start;
 save(key+'/trigger.json',{selectedEnd:selected.end,targetStart:target.start,positionMismatch:mismatch,fallbackTriggered:mismatch,usesExpectedAnswer:false});
 if(!mismatch)return JSON.stringify(value);
 usedFallback=true;const roles=await stage(fs[key],'fallback');const trace=selectPrefixRole(input,roles,read('chains.json')[key.slice(0,-6)]);save(key+'/selection-trace.json',trace);
 const fallbackSelection=parseSelection(body,JSON.stringify(trace.selection));if(fallbackSelection.end!==target.start)throw Error('Fallback is not adjacent to target');
 return JSON.stringify(trace.selection);
 });"""
assert needle in s;s=s.replace(needle,replacement);(p/'benchmark.mjs').write_text(s)
s=(direct/'run-temporary.py').read_text();a=s.index('gate=json.loads(');z=s.index("version=get(11434",a)
s=s[:a]+"gate=json.loads((O.with_name('candidate-selection-direct-adjacency-routing-audit-2026-11-28')/'summary.json').read_text());assert gate['routedPass']==7 and not gate['regressed'],'Offline routing gate not met'\n"+s[z:]
(p/'run-temporary.py').write_text(s)
s=(direct/'report.py').read_text().replace("assert x['requestsSent']==1;","assert x['requestsSent'] in [1,2];assert x['requestsSent']==1+int(x['usedFallback']);")
s=s.replace("'httpRequests':len(r)","'httpRequests':sum(x['requestsSent'] for x in r)")
s=s.replace('14b思考ON＋固定候補の直接引用選択の全回帰','14b思考ON＋直接引用選択と対象名詞位置不一致時のみ役割分類の全回帰')
(p/'report.py').write_text(s)
(p/'DESIGN.txt').write_text('固定66条件を維持。各ケースは保存済み14b思考ONの直接選択リクエストを1回送信。完了かつ有効な引用について、コードポイントendが対象名詞startに等しい場合はそのまま採用。不一致の場合だけ、同一入力/候補/設定の保存済み役割分類リクエストを1回追加。役割分類を固定controllerで選択に変換し対象隣接も検証。不正応答・未完了には切替せず失敗。期待値は最終採点だけ。各ケース最大2HTTP、再送なし。全件を事前固定し最初の不合格で停止。保存応答7件のオフライン監査6/7から7/7を受けた前向き確認であり、監査を新規実行の成功として数えない。66/66だけ次の未見20件へ進む。本体/通常設定/commit/push変更なし、一時サーバー停止。\n')
save('frozen-hashes.json',{f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','fallback-requests.json','expected.PRIVATE.json','provenance.json','expected-models.json','chains.json','prefix-role.mjs','benchmark.mjs','DESIGN.txt']})
print('66 conditions frozen, maximum 132 HTTP, no inference sent')

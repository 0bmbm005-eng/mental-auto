# coding: utf-8
import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent;base=b/'candidate-selection-role-model-eleven-ab-2026-11-28';old=json.loads((base/'requests.json').read_text());gs=json.loads((base/'expected.PRIVATE.json').read_text());ch=json.loads((base/'chains.json').read_text());out={};gold={};chains={};diff=[]
for case in ['T3','H1','I','M','RGT1']:
 original=old[case+'-fourteen-scope']
 for arm,thinking in [('off',False),('on',True)]:
  q=copy.deepcopy(original);q['think']=thinking;q['options']['num_predict']=4096;key=case+'-'+arm+'-scope';out[key]=q;gold[key]=gs[case+'-fourteen-scope'];chains[case+'-'+arm]=ch[case+'-fourteen']
 a=copy.deepcopy(out[case+'-on-scope']);a['think']=False;assert a==out[case+'-off-scope'];diff.append({'caseId':case,'onlyDifference':'think','bothNumPredict':4096})
for f,x in [('requests.json',out),('fallback-requests.json',{}),('expected.PRIVATE.json',gold),('chains.json',chains),('diff-check.json',diff)]: (p/f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
for f in ['expected-models.json','prefix-role.mjs','selection-guard.mjs']:(p/f).write_bytes((base/f).read_bytes())
s=(base/'run-temporary.py').read_text().replace("previous=json.loads((O.with_name('candidate-selection-single-concurrency-two-2026-11-26')/'server-settings-before.json').read_text())['model'];assert model['digest']==previous['digest']", "expectedDigest=json.loads((O/'expected-models.json').read_text())[name];assert model['digest']==expectedDigest");(p/'run-temporary.py').write_text(s)
s=(base/'benchmark.mjs').read_text().replace('AbortSignal.timeout(120000)','AbortSignal.timeout(240000)').replace('raw.eval_count<512','raw.eval_count<4096');(p/'benchmark.mjs').write_text(s)
(p/'DESIGN.txt').write_text('インストール済みqwen3:14b-q4_K_Mのthink false/true比較。T3/H1/I/M/RGT1を送信前固定、各版各1回計10HTTP、off→onのケース順で全件直列。両版num_predict4096/temperature0/seed42/streamfalse、指示/Schema/入力/候補順/controller固定。リクエスト差分はthinkだけ。240秒応答タイムアウト、完了done=true/done_reason=stop/出力4096未満/入力32768未満を要求。打切り・タイムアウト・形式不正を失敗として残し再送しない。thinkingフィールドの有無とトークン数も保存。期待値は採点のみ。ウォームアップなし、速度比較の証拠としない。改善あり退行なしのみ全回帰。モデルdigestとOllamaバージョン照合。通常設定/本体変更/commit/pushなし。一時11435を停止。\n')
(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','fallback-requests.json','expected.PRIVATE.json','chains.json','diff-check.json','expected-models.json','prefix-role.mjs','selection-guard.mjs','benchmark.mjs','DESIGN.txt']},indent=2)+'\n');print('10 requests frozen; think is the only pair difference')

# coding: utf-8
import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent;base=b/'candidate-selection-prefix-predicate-eleven-ab-2026-11-28';old=json.loads((base/'requests.json').read_text());gs=json.loads((base/'expected.PRIVATE.json').read_text());oldchains=json.loads((base/'chains.json').read_text());out={};gold={};chains={};diff=[]
for arm,model in [('nine','qwen3.5:9b'),('fourteen','qwen3:14b-q4_K_M')]:
 for k,q in old.items():
  if not k.endswith('-control-scope'):continue
  c=k[:-14];v=copy.deepcopy(q);v['model']=model;key=c+'-'+arm+'-scope';out[key]=v;gold[key]=gs[k];chains[c+'-'+arm]=oldchains[c+'-control']
for k,q in out.items():
 if '-nine-' in k:
  other=copy.deepcopy(out[k.replace('-nine-','-fourteen-')]);other['model']=q['model'];assert other==q;diff.append({'caseId':k[:-11],'onlyRequestChange':'model','before':q['model'],'after':'qwen3:14b-q4_K_M'})
for f,x in [('requests.json',out),('fallback-requests.json',{}),('expected.PRIVATE.json',gold),('chains.json',chains),('diff-check.json',diff)]: (p/f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
tags=json.loads((base/'temporary-tags.raw.json').read_text())['models'];digests={m['name']:m['digest'] for m in tags if m['name'] in ['qwen3.5:9b','qwen3:14b-q4_K_M']};assert len(digests)==2;(p/'expected-models.json').write_text(json.dumps(digests,indent=2)+'\n')
runner=(base/'run-temporary.py').read_text().replace("OLLAMA_NOPRUNE='1'","OLLAMA_NOPRUNE='1',OLLAMA_MAX_LOADED_MODELS='1'").replace("'OLLAMA_DEBUG','OLLAMA_NOPRUNE'","'OLLAMA_DEBUG','OLLAMA_NOPRUNE','OLLAMA_MAX_LOADED_MODELS'");needle="save('version-model-preflight.json'";at=runner.index(needle);runner=runner[:at]+"expectedModels=json.loads((O/'expected-models.json').read_text());assert all(any(m['name']==n and m['digest']==h for m in models) for n,h in expectedModels.items()),'Installed model digest mismatch'\n "+runner[at:];(p/'run-temporary.py').write_text(runner)
for f in ['benchmark.mjs','selection-guard.mjs']:(p/f).write_bytes((base/f).read_bytes())
s=(p/'benchmark.mjs').read_text().replace(",key.includes('-evidence-')",'');(p/'benchmark.mjs').write_text(s);(p/'prefix-role.mjs').write_bytes((base/'original-prefix-role.mjs').read_bytes())
(p/'DESIGN.txt').write_text('新方針:インストール済みモデルの変更を比較。qwen3.5:9bとqwen3:14b-q4_K_Mのモデル識別子以外は同じ11ケース・指示・Schema・controller・生成設定（temperature0/seed42/num_predict512/thinkfalse/streamfalse）。期待値は採点のみ。現行9b11件→14b11件、全件直列各1回、再送・補正なし22HTTP。ロード切替があるので速度比較には使わない。通常サーバーは維持、一時11435のみmax_loaded_models1/並列2/context32768。バージョンと両モデルdigestを照合。モデル系列/量子化も異なるためパラメータ数だけの効果と断定しない。改善あり退行なしなら全回帰。全回帰/未見20件/速度評価を終えるまで採用しない。結果によるケース変更なし。本体/通常設定変更/commit/pushなし。一時サーバー停止。\n')
(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','fallback-requests.json','expected.PRIVATE.json','chains.json','diff-check.json','expected-models.json','prefix-role.mjs','benchmark.mjs','selection-guard.mjs','DESIGN.txt']},indent=2)+'\n');print('22 conditions fixed; pair differences are model identifier only')

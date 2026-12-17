# coding: utf-8
import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent;base=b/'candidate-selection-prefix-role-ten-ab-2026-11-28';old=json.loads((base/'requests.json').read_text());gs=json.loads((base/'expected.PRIVATE.json').read_text());chains0=json.loads((base/'chains.json').read_text());out={};gold={};chains={};diff=[]
example='例：原文「先週、翌日読む予定だった資料を机に置いた。」の対象「資料」では、「先週、翌日読む予定だった」と「翌日読む予定だった」の差分「先週、」は置いた時点なのでmainです。「翌日読む予定だった」と「読む予定だった」の差分「翌日」は読む予定の時点なのでmodifierです。例：原文「一昨日、玄関にあった靴を今朝磨いた。」の対象「靴」では、「一昨日、玄関にあった」と「玄関にあった」の差分「一昨日、」は靴が玄関にあった時点なのでmodifierです。「今朝」は磨いた時点であり、一昨日の修飾時点と区別します。読点だけでroleを決めないでください。'
for c,chain in chains0.items():
 q=old[c+'-scope'];v=copy.deepcopy(q);marker='\n出力JSON Schema:\n';assert v['messages'][0]['content'].count(marker)==1;v['messages'][0]['content']=v['messages'][0]['content'].replace(marker,example+marker,1);rev=copy.deepcopy(v);rev['messages'][0]['content']=rev['messages'][0]['content'].replace(example,'',1);assert rev==q
 for arm,body in [('control',q),('examples',v)]:
  k=c+'-'+arm+'-scope';out[k]=body;gold[k]=gs[c+'-scope'];chains[c+'-'+arm]=chain
 diff.append({'caseId':c,'onlyChange':'system example paragraph','added':example})
for f,v in [('requests.json',out),('fallback-requests.json',{}),('expected.PRIVATE.json',gold),('chains.json',chains),('diff-check.json',diff)]: (p/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['run-temporary.py','benchmark.mjs','selection-guard.mjs','prefix-role.mjs']:(p/f).write_bytes((base/f).read_bytes())
(p/'DESIGN.txt').write_text('役割分類方針第2案:対になる別語彙ラベル例1段落のみ追加。原文/候補/比較データ/role→引用controller/Schema/モデル/設定固定。対照と追加版10件各1回、全件直列・全件実行・再送なし・20HTTP・ウォームアップなし。送信前に例文だけの差分を検証し全リクエスト固定。期待値は最終引用の採点だけ。中間roleに独立goldはなく最終引用で評価。改善あり退行なしの場合だけ全回帰へ。結果を見た差し替えなし。本体/通常設定変更/commit/pushなし。一時サーバー停止。\n')
(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','fallback-requests.json','expected.PRIVATE.json','chains.json','diff-check.json','benchmark.mjs','prefix-role.mjs','selection-guard.mjs','DESIGN.txt']},indent=2)+'\n');print('20 requests frozen; added paragraph is the only pair difference')

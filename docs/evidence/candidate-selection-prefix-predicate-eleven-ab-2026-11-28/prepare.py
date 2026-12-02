# coding: utf-8
import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent;base=b/'candidate-selection-prefix-role-balanced-ten-ab-2026-11-28';full=b/'candidate-selection-prefix-role-balanced-full-regression-2026-11-28';old=json.loads((base/'requests.json').read_text());gs=json.loads((base/'expected.PRIVATE.json').read_text());ch=json.loads((base/'chains.json').read_text());cases={d['caseId']:old[d['caseId']+'-examples-scope'] for d in json.loads((base/'diff-check.json').read_text())};g={c:gs[c+'-examples-scope'] for c in cases};cases['H1']=json.loads((full/'requests.json').read_text())['F002-scope'];g['H1']=json.loads((full/'expected.PRIVATE.json').read_text())['F002-scope'];ch['H1']=json.loads((full/'chains.json').read_text())['F002'];out={};gold={};chains={};diff=[]
addition='各prefixのroleを決める前に、その表現が係る動作・状態の述語を原文の連続部分文字列としてpredicateQuoteに引用してください。引用は1〜32コードポイントとし、時点表現自体ではなく、それがいつの動作・状態を表すのかを原文に基づいて対応づけてください。対象の修飾動作と、対象を扱う主動作を区別してください。'
for c,q in cases.items():
 v=copy.deepcopy(q);prefix=q['messages'][0]['content'].split('出力JSON Schema:\n')[0];schema=v['format'];item=schema['properties']['prefixRoles']['items'];props=item['properties'];item['properties']={'pairIndex':props['pairIndex'],'predicateQuote':{'type':'string','minLength':1,'maxLength':32},'role':props['role']};item['required']=['pairIndex','predicateQuote','role'];v['messages'][0]['content']=prefix+addition+'\n出力JSON Schema:\n'+json.dumps(schema,ensure_ascii=False,indent=2)+'\n';assert v['messages'][1:]==q['messages'][1:] and v['options']==q['options']
 for arm,body in [('control',q),('evidence',v)]:key=c+'-'+arm+'-scope';out[key]=body;gold[key]=g[c];chains[c+'-'+arm]=ch[c if c=='H1' else c+'-examples']
 diff.append({'caseId':c,'addedInstruction':addition,'changes':['predicateQuote before role in output','source substring validation'],'inputUnchanged':True})
for f,x in [('requests.json',out),('fallback-requests.json',{}),('expected.PRIVATE.json',gold),('chains.json',chains),('diff-check.json',diff)]: (p/f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
for f in ['run-temporary.py','selection-guard.mjs']:(p/f).write_bytes((base/f).read_bytes())
(p/'original-prefix-role.mjs').write_bytes((base/'prefix-role.mjs').read_bytes())
(p/'prefix-role.mjs').write_text("""import {selectPrefixRole as original} from './original-prefix-role.mjs';
export function selectPrefixRole(input,value,chain,evidence=false){
 if(!evidence)return original(input,value,chain);
 if(!value||typeof value!=='object'||Array.isArray(value)||Object.keys(value).length!==2||!Array.isArray(value.prefixRoles))throw Error('Invalid evidence roles');
 for(const r of value.prefixRoles){if(!r||Object.keys(r).length!==3||typeof r.predicateQuote!=='string'||!r.predicateQuote.trim()||Array.from(r.predicateQuote).length>32||!input.quote.includes(r.predicateQuote))throw Error('Predicate not in source');}
 const projected={mentionId:value.mentionId,prefixRoles:value.prefixRoles.map(r=>({pairIndex:r.pairIndex,role:r.role}))};const result=original(input,projected,chain);return {...result,predicateEvidence:value.prefixRoles};
}\n""")
s=(base/'benchmark.mjs').read_text().replace("selectPrefixRole(input,value,read('chains.json')[key.slice(0,-6)])", "selectPrefixRole(input,value,read('chains.json')[key.slice(0,-6)],key.includes('-evidence-'))");(p/'benchmark.mjs').write_text(s)
(p/'DESIGN.txt').write_text('意味役割方式第3案。述語引用をroleの前に返す1リクエスト方式。前回の対例追加版を対照とし、11件各条件1回計22HTTP・全件直列・再送なし・ウォームアップなし。原文/候補/候補順/prefix比較/role→引用規則/モデル/設定固定。追加は述語引用指示と対応Schema、原文連続部分文字列検証。述語の意味自体には独立goldなし。過去の自由イベント抽出2段とは異なり、候補差分ごとの係り先を同じリクエストで引用し役割分類する。期待値は最終引用採点だけ。送信前に全入力と設定固定、結果を見た差し替えなし。改善あり退行なしの場合のみ全回帰。全回帰/未見20件/速度評価前は採用しない。本体/通常設定変更/commit/pushなし。一時サーバー停止。\n')
(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','fallback-requests.json','expected.PRIVATE.json','chains.json','diff-check.json','prefix-role.mjs','original-prefix-role.mjs','selection-guard.mjs','benchmark.mjs','DESIGN.txt']},indent=2)+'\n');print('22 conditions fixed; source/candidate payload unchanged')

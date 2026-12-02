# coding: utf-8
from pathlib import Path
import json,hashlib
root=Path('/Users/kei/projects/mental-auto/docs/evidence');base=root/'candidate-selection-modifier-chain-one-sentence-ab-2026-11-27';out=root/'candidate-selection-explicit-candidate-checks-ab-2026-11-27';out.mkdir(exist_ok=False)
read=lambda f:json.loads((base/f).read_text());old=read('requests.json');gold=read('expected.PRIVATE.json');pre=read('preflight.json');req={};expected={};groups={};original={};marker=chr(10)+'出力JSON Schema:'+chr(10)
extra='各候補を候補順に評価し、対象名詞出現を修飾するかをmodifiesTarget、修飾節内の必要な部分が欠落するかをomitsModifier、主節の語句が混入するかをincludesMainClauseとしてcandidateChecksに返し、その判定に基づいて修飾全体を過不足なく表す候補をselectedQuoteに選んでください。'
def checked(r):
 q=json.loads(json.dumps(r));u=json.loads(q['messages'][1]['content']);schema=json.loads(json.dumps(q['format']));check={'type':'object','properties':{'quote':{'type':'string','enum':u['candidateQuotes']},'modifiesTarget':{'type':'boolean'},'omitsModifier':{'type':'boolean'},'includesMainClause':{'type':'boolean'}},'required':['quote','modifiesTarget','omitsModifier','includesMainClause'],'additionalProperties':False}
 schema['properties']={'candidateChecks':{'type':'array','items':check,'minItems':len(u['candidateQuotes']),'maxItems':len(u['candidateQuotes'])},**schema['properties']};schema['required']=['candidateChecks','mentionId','selectedQuote'];q['format']=schema
 prefix=q['messages'][0]['content'].split(marker)[0];q['messages'][0]['content']=prefix.replace('候補順に意味はありません。',extra+'候補順に意味はありません。')+marker+json.dumps(schema,ensure_ascii=False,indent=2);return q
for i in range(1,9):
 key='gate-'+str(i)+'-chain';r=old[key]
 for mode in ['control','checks']:
  n='gate-'+str(i)+'-'+mode;req[n]=r if mode=='control' else checked(r);expected[n]=gold[key];groups[n]='gate-'+mode;original[n]=r
for key,r in old.items():
 if pre['groups'][key]=='validation':
  n=key+'-checks';req[n]=checked(r);expected[n]=gold[key];groups[n]='validation';original[n]=r
for n,r in req.items():
 assert r['messages'][1:]==original[n]['messages'][1:]
 for f in ['model','options','think','stream']:assert r[f]==original[n][f]
 u=json.loads(r['messages'][1]['content']);g=expected[n];a,b=g['expectedSpan'];assert u['quote'][a:b]==g['expectedQuote']
for f,v in [('requests.json',req),('original-requests.json',original),('expected.PRIVATE.json',expected),('preflight.json',dict(groups=groups,maxRequests=78,gateRequests=16,conditionalValidation=62,onlyOutputChecksInstructionAndSchemaChanged=True,modelSettingsCandidatesFixed=True,codepointsVerified=True,noRetries=True))]:(out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'DESIGN.txt').write_text('対照は修飾連鎖1文版。比較は候補ごとの3つの真偽判定を引用選択前に出力。追加の出力指示とSchemaを変更し、元の選択基準・入力・候補順・モデル・設定を固定。判定の真偽自体を正解としてモデルに与えない。生の判定と引用を保存。モデルの判定を使った再試行や引用補正なし。\n8条件各版1回16件。比較8/8時だけ事前固定62条件を各1回。最大78件。判定配列の構造・件数・順序も検証。不正や出力打切りは不合格。全件合格でも本体取り込みなし。\n'+extra+'\n')
bench=(base/'benchmark.mjs').read_text().replace("==='gate-chain'","==='gate-checks'");needle="writeFileSync(new URL(variant+'/content.raw.txt',root),raw.message.content);return raw.message.content;";assert needle in bench
adapter="""writeFileSync(new URL(variant+'/content.raw.txt',root),raw.message.content);
  if(!body.format.properties.candidateChecks)return raw.message.content;
  const u=JSON.parse(body.messages.find(m=>m.role==='user').content),v=JSON.parse(raw.message.content);
  if(!v||Object.keys(v).sort().join(',')!=='candidateChecks,mentionId,selectedQuote'||!Array.isArray(v.candidateChecks)||v.candidateChecks.length!==u.candidateQuotes.length)throw Error('Invalid candidate checks');
  for(let i=0;i<v.candidateChecks.length;i++){const c=v.candidateChecks[i];if(!c||Object.keys(c).sort().join(',')!=='includesMainClause,modifiesTarget,omitsModifier,quote'||c.quote!==u.candidateQuotes[i]||['modifiesTarget','omitsModifier','includesMainClause'].some(k=>typeof c[k]!=='boolean'))throw Error('Invalid check type/order');}
  return JSON.stringify({mentionId:v.mentionId,selectedQuote:v.selectedQuote});"""
bench=bench.replace(needle,adapter);(out/'benchmark.mjs').write_text(bench);(out/'run-temporary.py').write_text((base/'run-temporary.py').read_text());(out/'prepare.py').write_text(Path(__file__).read_text())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','original-requests.json','expected.PRIVATE.json','preflight.json','DESIGN.txt','benchmark.mjs']},indent=2)+'\n');print(out)

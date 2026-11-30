from pathlib import Path
import json,copy,hashlib
O=Path(__file__).resolve().parent;P=O.with_name('candidate-selection-new-four-parallel-two-2026-11-26')
a=json.loads((P/'requests/A-R.json').read_text());b=copy.deepcopy(a);sentence='対象を限定する修飾部分だけを選び、その修飾を受ける名詞そのものは引用に含めない。';anchor='候補順に意味はありません。';assert b['messages'][0]['content'].count(anchor)==1;b['messages'][0]['content']=b['messages'][0]['content'].replace(anchor,sentence+anchor)
x=copy.deepcopy(b);x['messages'][0]['content']=x['messages'][0]['content'].replace(sentence,'',1);assert x==a
u=json.loads(a['messages'][1]['content']);assert u['quote'][0:2]=='青い' and u['quote'][0:3]=='青い袋';assert u['candidateQuotes']==['青い','青い袋']
(O/'requests').mkdir();(O/'requests/control.json').write_bytes((P/'requests/A-R.json').read_bytes());(O/'requests/modified.json').write_text(json.dumps(b,ensure_ascii=False,indent=2)+'\n')
(O/'preflight.json').write_text(json.dumps({'onlySpecifiedSentenceAdded':True,'sentence':sentence,'insertion':'候補順に意味はありません。の直前','inputAndCandidatesUnchanged':True,'generationSettingsSchemaUnchanged':True,'goldOnlyForScoring':True,'plannedCalls':2,'warmupGenerationCalls':0,'sourceSha256':hashlib.sha256((P/'requests/A-R.json').read_bytes()).hexdigest()},ensure_ascii=False,indent=2)+'\n')
(O/'expected.PRIVATE.json').write_text(json.dumps({'quote':'青い','span':[0,2],'rank':1,'priorWrongQuote':'青い袋','priorWrongSpan':[0,3]},ensure_ascii=False,indent=2)+'\n')
driver=(P/'run-temporary.py').read_text().replace("O/'requests/A-S.json'","O/'requests/control.json'")
(O/'run-temporary.py').write_text(driver)
print('差分は指定の1文だけ。コードポイント範囲・候補順を確認済み。生成は計2回のみ。')

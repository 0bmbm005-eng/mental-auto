import pathlib,json
O=pathlib.Path(__file__).parent
def read(n):return json.loads((O/n).read_text())
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
r=read('response.raw.json');v=json.loads(r['message']['content']);save('output.json',v)
scope={'__file__':str(O/'structural-validator.py')};exec((O/'structural-validator.py').read_text(),scope);scope['validate'](v,read('request.json')['format'])
i=read('input.proposed.json');expected={x['mentionId']:''.join(x['modifierQuotes']) for x in read('expected-before.proposed.json')['mappingsUnordered']};rows=[]
for m in i['nounMentions']:
    matches=[x for x in v['mappings'] if x['mentionId']==m['mentionId']]
    mods=matches[0]['modifierQuotes'] if len(matches)==1 else []
    combined=''.join(mods);other=expected['n2' if m['mentionId']=='n1' else 'n1']
    rows.append({'mentionId':m['mentionId'],'returnedModifierQuotes':mods,'idExactlyOnce':len(matches)==1,'requiredModifiersPreserved':combined==expected[m['mentionId']],'otherModifierContaminationObserved':any(q in other and q not in expected[m['mentionId']] for q in mods),'allReturnedQuotesExact':all(q and q in i['quote'] for q in mods),'quotePrecisionNote':'引用なしの場合は検査対象0件。必要修飾保持の成功ではない。' if not mods else '各引用の原文一致を確認。意味対応とは別。','combinedExpectedRangeBeforeNoun':bool(combined) and i['quote'][m['start']-len(combined):m['start']]==combined})
checks={'schema':not scope['errors'],'normalCompletion':r.get('done') is True and r.get('done_reason')=='stop','idsExactlyOnce':sorted(x['mentionId'] for x in v['mappings'])==['n1','n2']}
save('evaluation.json',{'globalChecks':checks,'schemaErrors':scope['errors'],'perMention':rows,'overallPass':all(checks.values()) and all(x['requiredModifiersPreserved'] and x['allReturnedQuotesExact'] and not x['otherModifierContaminationObserved'] for x in rows),'semanticReview':'REPORT.txtの人による分析を参照','postprocessing':'JSON解析・照合・採点のみ。補完・削除・辞書形化・対象復元・有効実施変換なし。','execution':{k:r.get(k) for k in ['model','created_at','done','done_reason','total_duration','load_duration','prompt_eval_count','eval_count']}})
assert v==json.loads(read('response.raw.json')['message']['content'])
print(json.dumps(read('evaluation.json'),ensure_ascii=False,indent=2))

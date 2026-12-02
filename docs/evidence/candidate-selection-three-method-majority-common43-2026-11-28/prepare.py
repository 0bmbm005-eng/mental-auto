# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');prior=base/'candidate-selection-three-method-majority-2026-11-28';out=base/'candidate-selection-three-method-majority-common43-2026-11-28';out.mkdir(exist_ok=False);s=json.loads((prior/'summary.json').read_text());assert s['eligibleFor43']
suite=base/'candidate-selection-frozen-common-suite-2026-11-27';qs=json.loads((suite/'requests.json').read_text());gs=json.loads((suite/'expected.PRIVATE.json').read_text());templates=json.loads((prior/'requests.json').read_text());requests={};gold={};schedule=[]
order=sorted(qs,key=lambda k:(gs[k]['caseId']!='T8',list(qs).index(k)))
for fixture in order:
 baseq=qs[fixture];d=json.loads(baseq['messages'][1]['content']);case=gs[fixture]['caseId'];schedule.append({'suiteId':fixture,'caseId':case})
 for mode in ['word','short','id']:
  q=copy.deepcopy(baseq);t=templates['EN1-'+mode];q['messages'][0]=copy.deepcopy(t['messages'][0])
  if mode=='id':
   data=copy.deepcopy(d);data['candidates']=[{'candidateId':'candidate_'+str(i+1),'quote':c} for i,c in enumerate(data.pop('candidateQuotes'))];q['messages'][1]['content']=json.dumps(data,ensure_ascii=False);q['format']=copy.deepcopy(t['format']);q['format']['properties']['selectedCandidateId']['enum']=[c['candidateId'] for c in data['candidates']]
   # Keep this representation's candidate count enum consistent in the mirrored schema.
   text=q['messages'][0]['content'];at=text.index('出力JSON Schema:');q['messages'][0]['content']=text[:at]+'出力JSON Schema:\n'+json.dumps(q['format'],ensure_ascii=False,indent=2)
  else:q['format']['properties']['selectedQuote']['enum']=d['candidateQuotes']
  for f in ['model','options','think','stream']:assert q[f]==t[f]
  assert d['quote'][gs[fixture]['expectedSpan'][0]:gs[fixture]['expectedSpan'][1]]==gs[fixture]['expectedQuote']
  requests[fixture+'-'+mode]=q
 gold[fixture]=gs[fixture]
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold),('schedule.json',schedule)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'run-temporary.py').write_bytes((prior/'run-temporary.py').read_bytes())
src=(prior/'benchmark.mjs').read_text();old="rows.push(row);save(variant+'/evaluation.json',row);save('results.json',rows);console.log(JSON.stringify(row));";assert old in src
new=old+"\n if(variant.endsWith('-id')){const group=rows.slice(-3),votes=new Map();for(const x of group)if(!x.error&&x.selection)votes.set(x.selection.selectedQuote,(votes.get(x.selection.selectedQuote)||0)+1);const winning=[...votes].find(([quote,count])=>count>=2)?.[0];const expected=gold[variant.split('-')[0]];const good=winning===expected.expectedQuote&&group.some(x=>x.selection?.selectedQuote===winning&&x.selection.start===expected.expectedSpan[0]&&x.selection.end===expected.expectedSpan[1]);save('progress.json',{completedCases:rows.length/3,passedCases:rows.filter((x,i)=>i%3===2).length-(good?0:1),stopOnFailure:!good,lastSuiteId:variant.split('-')[0],winningQuote:winning??null});if(!good){console.log('Stopped at first failed ensemble case');break;}}"
(out/'benchmark.mjs').write_text(src.replace(old,new))
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','schedule.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('共通43固定リクエストの候補内容・順序・期待値を変更せず3方式の多数決で検証。送信順はT8を最初、その後は固定セットの既存順。各ケースword→short→idを1回ずつ直列。最初の多数決不合格で打ち切り、未実行は合格扱いしない。予定43件/最大129リクエスト、追加試行・補正・決選なし。2票以上の同一候補のみ採用。全不一致・不正も不合格。各表現の指示・例示は直前の新規4件と同じでID enumだけ候補数に合わせる。過去結果から方式選択している既知例の評価で、一般精度や再現性の証明ではない。本体変更・通常設定変更なし。\n')
print('43 cases / 129 possible requests fixed; T8 first, stop at first failed majority')

from pathlib import Path
import json,copy,hashlib,datetime
O=Path(__file__).resolve().parent;P=O.with_name('candidate-selection-temp-server-parallel-two-2026-11-26');(O/'requests').mkdir()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
template=json.loads((P/'requests/A-I.json').read_text());convention=json.loads(template['messages'][1]['content'])['spanConvention']
# Freeze all four cases before any generation, including warmup.
cases=[('P','今朝磨いた靴を玄関に置いた。','靴',['磨いた','今朝磨いた'],'今朝磨いた','時間表現「今朝」を保持、正解候補2位'),('Q','その後、先週借りた本を返した。','本',['その後、先週借りた','先週借りた'],'先週借りた','つなぎ「その後、」を除外し「先週」を保持、正解候補2位'),('R','青い袋を椅子に掛けた。','袋',['青い','青い袋'],'青い','色の修飾。中心名詞は引用に含めない。正解候補1位'),('S','昨夜修理した時計を机に置いた。','時計',['昨夜修理した','修理した'],'昨夜修理した','時間表現「昨夜」を保持、正解候補1位')]
gold={};fixed=[]
for k,q,noun,choices,answer,rationale in cases:
 assert q.count(noun)==1;start=q.index(noun);mention=k.lower()+'001';spans=[]
 for choice in choices:
  assert q.count(choice)==1;pos=q.index(choice);assert q[pos:pos+len(choice)]==choice;spans.append([pos,pos+len(choice)])
 gstart=q.index(answer);gold[k]={'expectedQuote':answer,'expectedSpan':[gstart,gstart+len(answer)],'expectedRank':choices.index(answer)+1,'mentionId':mention,'rationale':rationale};assert q[slice(*gold[k]['expectedSpan'])]==answer
 u={'sourceId':k,'quote':q,'nounMentions':[{'mentionId':mention,'coreQuote':noun,'start':start,'end':start+len(noun)}],'spanConvention':convention,'selectionTargetId':mention,'candidateQuotes':choices};req=copy.deepcopy(template);req['messages'][1]['content']=json.dumps(u,ensure_ascii=False)
 data=(json.dumps(req,ensure_ascii=False,indent=2)+'\n').encode()
 for mode in ['A','B']:(O/'requests'/f'{mode}-{k}.json').write_bytes(data)
 assert (O/'requests'/f'A-{k}.json').read_bytes()==(O/'requests'/f'B-{k}.json').read_bytes()
 fixed.append({'caseId':k,'input':u,'candidateSpans':spans,'expected':gold[k],'codePoints':[{'index':i,'char':c} for i,c in enumerate(q)],'requestSha256':hashlib.sha256(data).hexdigest()})
save(O/'expected.PRIVATE.json',gold);save(O/'frozen-cases.PRIVATE.json',{'frozenAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'allNew':True,'selectionReason':'docs/evidenceの保存済み単件候補選択はI/L/M/vase-unseenのみ。対象外の合格済みケースなし。4件すべて事前設計。','order':['P','Q','R','S'],'parallelGroups':[['P','Q'],['R','S']],'noReplacementAfterResults':True,'cases':fixed})
save(O/'frozen-input-hashes.json',{str(f.relative_to(O)):hashlib.sha256(f.read_bytes()).hexdigest() for f in O.rglob('*.json')})
s=(P/'benchmark.py').read_text().replace("P=O.with_name('candidate-selection-single-concurrency-two-2026-11-26')","P=O.with_name('candidate-selection-temp-server-parallel-two-2026-11-26')")
s=s.replace("['L','M','V','I']","['P','Q','R','S']").replace("[['L','M'],['V','I']]","[['P','Q'],['R','S']]").replace("reqs['I']","reqs['S']").replace('L→M→V→I','P→Q→R→S').replace('LM concurrent then VI concurrent','PQ concurrent then RS concurrent')
s=s.replace("assert not (O/'warmup').exists(),'No reruns'","assert not (O/'warmup').exists(),'No reruns'\nassert all(sha(O/f)==h for f,h in read(O/'frozen-input-hashes.json').items()),'Frozen cases changed'")
(O/'benchmark.py').write_text(s)
s=(P/'run-temporary.py').read_text().replace("requests/A-I.json","requests/A-S.json")
(O/'run-temporary.py').write_text(s)
s=(P/'report.py').read_text().replace('一時Ollama NUM_PARALLEL=2：単件直列A／2件並行B','別の新規4ケース：一時Ollama NUM_PARALLEL=2、単件直列A／2件並行B').replace('リクエストは前回単件のバイト列をA/Bとも保持、モデル・生成設定・Schema同一。','全4件を送信前に新規設計して固定。期待値・候補位置をコードポイント照合済み。A/Bの本文はバイト単位で同一、前回のモデル・生成設定・Schemaを保持。').replace('両方式L→M→V（花瓶）→I。B=LMの個別HTTPを同時送信、両完了後VI同時送信。','両方式P→Q→R→S。B=PQの個別HTTPを同時送信、両完了後RS同時送信。').replace('今回の固定4ケースで2件並行を採用候補とする。','別の4ケースでも精度維持と速度改善を確認した。今回の固定4ケースで2件並行を採用候補とする。')
s=s.replace("cleanup=read(O/'cleanup.json');", "assert all(hashlib.sha256((O/f).read_bytes()).hexdigest()==h for f,h in read(O/'frozen-input-hashes.json').items()),'Frozen cases changed'\ncleanup=read(O/'cleanup.json');")
(O/'report.py').write_text(s)
for c in fixed:print(c['caseId'],c['input']['quote'],c['input']['candidateQuotes'],c['candidateSpans'],'expected',c['expected']['expectedQuote'],c['expected']['expectedSpan'])

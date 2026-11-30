from pathlib import Path
import json,hashlib
root=Path('/Users/kei/projects/mental-auto/docs/evidence')
base=root/'candidate-selection-target-span-exclusion-gated-2026-11-27'
orders=root/'candidate-selection-time-retention-order-regression-2026-11-27'
out=root/'candidate-selection-span-filter-regression-holdout-2026-11-27';out.mkdir(exist_ok=True)
assert not (out/'requests.json').exists()
read=lambda p:json.loads(p.read_text())
old=read(base/'requests.json');gold=read(base/'expected.PRIVATE.json');pre=read(base/'preflight.json');orderreq=read(orders/'requests.json');ordergold=read(orders/'expected.PRIVATE.json')
req={};expected={};groups={};orig={};maps={}
remove='selectionTargetIdで指定された名詞の[start,end)と重なる候補は選ばず、その名詞の直前までの修飾部分を選んでください。'
def clean(r):
 q=json.loads(json.dumps(r));q['messages'][0]['content']=q['messages'][0]['content'].replace(remove,'');return q
def filtered(r):
 q=json.loads(json.dumps(r));u=json.loads(q['messages'][1]['content']);m=next(m for m in u['nounMentions'] if m['mentionId']==u['selectionTargetId']);keep=[];mapping=[]
 for rank,c in enumerate(u['candidateQuotes'],1):
  assert u['quote'].count(c)==1;s=u['quote'].index(c);e=s+len(c);overlap=s<m['end'] and e>m['start'];mapping.append(dict(quote=c,start=s,end=e,originalRank=rank,excluded=overlap))
  if not overlap:keep.append(c)
 assert keep;u['candidateQuotes']=keep;q['messages'][1]['content']=json.dumps(u,ensure_ascii=False);return q,mapping
# Emoji is one code point; other occurrences of same noun are not target overlaps.
t=clean(next(iter(old.values())));v=json.loads(t['messages'][1]['content']);v.update(quote='😀袋の横の赤い袋',selectionTargetId='t',nounMentions=[dict(mentionId='t',coreQuote='袋',start=7,end=8)],candidateQuotes=['袋の横の赤い','袋の横の赤い袋']);t['messages'][1]['content']=json.dumps(v,ensure_ascii=False);assert filtered(t)[1][0]['excluded']==False and filtered(t)[1][1]['excluded']==True

def add(name,r,g,group,apply):
 r=clean(r);q,mapping=filtered(r) if apply else (r,[])
 req[name]=q;orig[name]=r;maps[name]=mapping;gg=dict(g);v=json.loads(q['messages'][1]['content']);assert gg['expectedQuote'] in v['candidateQuotes'];gg['expectedRank']=v['candidateQuotes'].index(gg['expectedQuote'])+1;expected[name]=gg;groups[name]=group
for key in ['E4-order'+str(i) for i in range(3,7)]+['M-order1','I-order1','F4-order1','J1-order1']:
 for mode in ['control','filtered']:add('gate-'+key+'-'+mode,orderreq[key],ordergold[key],'gate-'+mode,mode=='filtered')
for key,r in old.items():
 if pre['groups'][key]=='regression':add(key+'-filtered',r,gold[key],'regression',True)
for key,r in orderreq.items():
 if key.startswith('E'):add(key+'-filtered',r,ordergold[key],'orders',True)
assert sum(g=='regression' for g in groups.values())==30
items=[('K1','😀昨日洗った白い皿を今朝棚に戻した。','皿',['昨日洗った白い皿','白い','昨日洗った白い','洗った白い'],'昨日洗った白い'),('K2','今朝、昨夜読んだ本を机に置いた。','本',['今朝、昨夜読んだ','昨夜読んだ本','昨夜読んだ','読んだ'],'昨夜読んだ'),('K3','それから使った箱を昨日捨てた。','箱',['使った','それから使った','それから使った箱'],'それから使った'),('K4','昨日、今夜着る予定だった上着を用意した。','上着',['着る予定だった','昨日、今夜着る予定だった','今夜着る予定だった上着','今夜着る予定だった'],'今夜着る予定だった')]
for cid,text,noun,candidates,answer in items:
 r=clean(next(iter(old.values())));u=json.loads(r['messages'][1]['content']);mid=cid.lower()+'001';pos=text.index(noun);u.update(sourceId=cid,quote=text,nounMentions=[dict(mentionId=mid,coreQuote=noun,start=pos,end=pos+len(noun))],selectionTargetId=mid,candidateQuotes=candidates);r['messages'][1]['content']=json.dumps(u,ensure_ascii=False);s=text.index(answer);g=dict(expectedQuote=answer,expectedSpan=[s,s+len(answer)],expectedRank=candidates.index(answer)+1)
 for mode in ['control','filtered']:add(cid+'-'+mode,r,g,'holdout-'+mode,mode=='filtered')
for name,q in req.items():
 u=json.loads(q['messages'][1]['content']);g=expected[name];a,b=g['expectedSpan'];assert u['quote'][a:b]==g['expectedQuote'];o=json.loads(orig[name]['messages'][1]['content']);u['candidateQuotes']=o['candidateQuotes'];assert u==o
 for field in ['model','options','format','think','stream']:assert q[field]==orig[name][field]
 assert q['messages'][0]==orig[name]['messages'][0]
assert len(req)==78
for f,v in [('requests.json',req),('original-requests.json',orig),('filter-mappings.json',maps),('expected.PRIVATE.json',expected),('preflight.json',dict(groups=groups,maxRequests=78,gate=16,conditionalRegression=30,conditionalOrders=24,conditionalHoldout=8,filterUsesGold=False,filterUsesUniqueSourceOccurrenceAndTargetSpan=True,retainedRelativeOrder=True,onlyCandidateListChanges=True,codepointSafetyChecksPassed=True))]:(out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'DESIGN.txt').write_text('対象名詞の位置と重なる候補だけを事前除外。期待値は除外に不使用。保持候補の相対順維持。候補集合を変更する別方式の比較。指示・モデル・設定・Schema固定。時間保持指示版を使用。\n8条件の対照比較16件。比較8/8なら保存30条件+候補順24条件。全54件合格時のみ未見K1-K4各版1回8件。最大78件。全計画結果前固定。単候補化も送信・採点。原順位・除外後順位記録。本体取り込みなし。\n')
bench=(orders/'benchmark.mjs').read_text();needle=" const caseId=variant.split('-')[0]"
assert needle in bench
gate=" const group=read('preflight.json').groups[variant];\n if(!group.startsWith('gate-') && rows.filter(r=>read('preflight.json').groups[r.variant]==='gate-filtered').some(r=>!r.pass)){save('gate.json',{passed:false});break;}\n if(group.startsWith('holdout-') && rows.filter(r=>['regression','orders'].includes(read('preflight.json').groups[r.variant])).some(r=>!r.pass)){save('holdout-gate.json',{passed:false});break;}\n"
bench=bench.replace(needle,gate+needle);(out/'benchmark.mjs').write_text(bench);(out/'run-temporary.py').write_text((orders/'run-temporary.py').read_text());(out/'prepare.py').write_text(Path(__file__).read_text())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','original-requests.json','filter-mappings.json','expected.PRIVATE.json','preflight.json','DESIGN.txt']},indent=2)+'\n')
print(out)

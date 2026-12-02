# coding: utf-8
from pathlib import Path
import json,hashlib,itertools
root=Path('/Users/kei/projects/mental-auto/docs/evidence');base=root/'candidate-selection-span-filter-regression-holdout-2026-11-27';out=root/'candidate-selection-span-filter-clear-scope-new-four-2026-11-27';out.mkdir(exist_ok=True)
template=json.loads((base/'K3-control/request.json').read_text());req={};orig={};gold={};groups={};maps={}
items=[('C1','私は、先に買った箱ではなく、それから使った箱を昨日捨てた。','箱',['使った','それから使った','それから使った箱'],'それから使った','clear-scope'),('C2','それから、昨日使った箱を捨てた。','箱',['それから、昨日使った','昨日使った','それから、昨日使った箱'],'昨日使った','clear-scope'),('N1','一昨日洗った厚い毛布を今朝しまった。','毛布',['厚い','洗った厚い','一昨日洗った厚い','一昨日洗った厚い毛布'],'一昨日洗った厚い','new-four'),('N2','今朝、昨晩焼いたパンを冷凍した。','パン',['今朝、昨晩焼いた','昨晩焼いたパン','焼いた','昨晩焼いた'],'昨晩焼いた','new-four'),('N3','明日返す予定だった雑誌を今日机に置いた。','雑誌',['返す予定だった','明日返す予定だった雑誌','明日返す予定だった'],'明日返す予定だった','new-four'),('N4','😀それから、先月修理した時計を棚に置いた。','時計',['それから、先月修理した','先月修理した時計','先月修理した','修理した'],'先月修理した','new-four')]
for cid,text,noun,candidates,answer,group in items:
 pos=text.rindex(noun);mid=cid.lower()+'001';start=text.index(answer)
 orders=list(itertools.permutations(candidates)) if group=='clear-scope' else [tuple(candidates)]
 for i,cands in enumerate(orders,1):
  r=json.loads(json.dumps(template));u=json.loads(r['messages'][1]['content']);u.update(sourceId=cid,quote=text,nounMentions=[dict(mentionId=mid,coreQuote=noun,start=pos,end=pos+len(noun))],selectionTargetId=mid,candidateQuotes=list(cands));r['messages'][1]['content']=json.dumps(u,ensure_ascii=False)
  for mode in ['control','filtered']:
   name=cid+'-order'+str(i)+'-'+mode;q=json.loads(json.dumps(r));v=json.loads(q['messages'][1]['content']);mapping=[];kept=[]
   for rank,c in enumerate(cands,1):
    assert text.count(c)==1;s=text.index(c);e=s+len(c);overlap=s<pos+len(noun) and e>pos;mapping.append(dict(quote=c,start=s,end=e,originalRank=rank,excluded=overlap))
    if not overlap:kept.append(c)
   if mode=='filtered':v['candidateQuotes']=kept;q['messages'][1]['content']=json.dumps(v,ensure_ascii=False)
   req[name]=q;orig[name]=r;maps[name]=mapping;gold[name]=dict(expectedQuote=answer,expectedSpan=[start,start+len(answer)],expectedRank=v['candidateQuotes'].index(answer)+1,originalRank=list(cands).index(answer)+1);groups[name]=group+'-'+mode
   assert text[start:start+len(answer)]==answer;assert text[pos:pos+len(noun)]==noun
assert len(req)==32
for f,v in [('requests.json',req),('original-requests.json',orig),('filter-mappings.json',maps),('expected.PRIVATE.json',gold),('preflight.json',dict(groups=groups,requests=32,sameSystemModelSettingsSchema=True,onlyCandidateListChangesBetweenMethods=True,codepointsVerified=True,noReplacementNoRetries=True))]:(out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'DESIGN.txt').write_text('K3係り先明確化と新規4ケースの位置除外方式比較。指示は前回と同一。C1/C2各6候補順×2方式=24件、N1-N4各2方式=8件、計32件各1回直列。期待値は採点専用。入力・候補・期待値を事前固定し結果後差替えなし。候補集合を変更した別方式として評価。失敗時も全32件保存。本体取り込みなし。\n')
(out/'SCOPE.txt').write_text('元K3: それから使った箱を昨日捨てた。\n読みA: それからが使った動作の順序を限定する。引用「それから使った」[0,7)。\n読みB: それからが文全体の出来事をつなぐ。引用「使った」[4,7)。昨日は捨てた時点。読点がなく名詞前の動詞に隣接するためAを事前期待値にしたが、Bの読みも排除できない。元K3の採点は変更しない。\nC1: 私は、先に買った箱ではなく、それから使った箱を昨日捨てた。対比する対象を区別する修飾節の順序を明示。私は/先に買った箱ではなく/を追加、箱・それから・使った・昨日・捨てたを維持。\nC2: それから、昨日使った箱を捨てた。読点でつなぎを分け、昨日を使ったの直前へ移して修飾節時点を明確化。箱・それから・昨日・使った・捨てたを維持。\nいずれの結果も元の誤選択の原因が曖昧さだったかは判定保留。\n')
bench=(base/'benchmark.mjs').read_text();start=bench.index(" const group=read('preflight.json')");end=bench.index('\n const caseId=',start);bench=bench[:start]+bench[end:];(out/'benchmark.mjs').write_text(bench);(out/'run-temporary.py').write_text((base/'run-temporary.py').read_text())
(out/'prepare.py').write_text(Path(__file__).read_text());(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','original-requests.json','filter-mappings.json','expected.PRIVATE.json','preflight.json','DESIGN.txt','SCOPE.txt']},indent=2)+'\n');print(out)

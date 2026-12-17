# coding: utf-8
from pathlib import Path
import json,itertools,hashlib
root=Path('/Users/kei/projects/mental-auto/docs/evidence');base=root/'candidate-selection-span-filter-clear-scope-new-four-2026-11-27';out=root/'candidate-selection-span-filter-new-four-all-orders-2026-11-27';out.mkdir(exist_ok=False)
read=lambda f:json.loads((base/f).read_text());old=read('requests.json');gold=read('expected.PRIVATE.json');req={};orig={};maps={};expected={};groups={}
for cid in ['N1','N2','N3','N4']:
 r=old[cid+'-order1-control'];u=json.loads(r['messages'][1]['content']);m=next(m for m in u['nounMentions'] if m['mentionId']==u['selectionTargetId']);full=u['candidateQuotes'];kept=[];excluded={}
 for i,c in enumerate(full):
  assert u['quote'].count(c)==1;s=u['quote'].index(c)
  if s<m['end'] and s+len(c)>m['start']:excluded[i]=c
  else:kept.append(c)
 for index,order in enumerate(itertools.permutations(kept),1):
  it=iter(order);cands=[excluded[i] if i in excluded else next(it) for i in range(len(full))];o=json.loads(json.dumps(r));v=dict(u);v['candidateQuotes']=cands;o['messages'][1]['content']=json.dumps(v,ensure_ascii=False)
  mapping=[]
  for rank,c in enumerate(cands,1):
   s=u['quote'].index(c);e=s+len(c);mapping.append(dict(quote=c,start=s,end=e,originalRank=rank,excluded=s<m['end'] and e>m['start']))
  for mode in ['control','filtered']:
   q=json.loads(json.dumps(o));w=dict(v)
   if mode=='filtered':w['candidateQuotes']=list(order);q['messages'][1]['content']=json.dumps(w,ensure_ascii=False)
   name=cid+'-order'+str(index)+'-'+mode;req[name]=q;orig[name]=o;maps[name]=mapping;g=dict(gold[cid+'-order1-control']);g['expectedRank']=w['candidateQuotes'].index(g['expectedQuote'])+1;g['originalRank']=cands.index(g['expectedQuote'])+1;expected[name]=g;groups[name]=mode
assert len(req)==40
for f,v in [('requests.json',req),('original-requests.json',orig),('filter-mappings.json',maps),('expected.PRIVATE.json',expected),('preflight.json',dict(groups=groups,requests=40,uniqueFilteredOrders=20,exclusionCandidateOriginalPositionsFixed=True,allSettingsAndSchemaFixed=True,codepointsVerified=True,noRetries=True))]:(out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'DESIGN.txt').write_text('N1/N2/N4の除外後3候補全6順、N3の2候補全2順、計20順を各方式1回。計40件。元候補方式の除外対象候補は元位置固定し残存候補の相対順だけ変える。元4候補全24順を調べたものではない。前回指定順の再登場も事前計画。指示・モデル・生成設定・Schema固定。候補集合変更方式の比較。期待値は採点専用。失敗でも全40件保存、結果後変更なし。本体取り込みなし。\n')
(out/'SCOPE.txt').write_text('今回の対象はN1-N4。元K3の曖昧さと不合格は未解決で、今回の結果によって取り消さない。\n')
(out/'benchmark.mjs').write_text((base/'benchmark.mjs').read_text());(out/'run-temporary.py').write_text((base/'run-temporary.py').read_text());(out/'prepare.py').write_text(Path(__file__).read_text())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','original-requests.json','filter-mappings.json','expected.PRIVATE.json','preflight.json','DESIGN.txt','SCOPE.txt']},indent=2)+'\n')
print(out)

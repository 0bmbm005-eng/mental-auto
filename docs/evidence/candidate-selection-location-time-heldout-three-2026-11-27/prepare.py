# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');out=base/'candidate-selection-location-time-heldout-three-2026-11-27';out.mkdir(exist_ok=False);src=base/'candidate-selection-t1-location-time-factorial-2026-11-27';q=next(iter(json.loads((src/'requests.json').read_text()).values()));requests={};gold={};pre=[]
for cid,time,place,verb,noun,main in [('B1','昨日','棚に','置いた','皿','を今朝洗った。'),('B2','昨夜','机に','並べた','写真','を今朝しまった。'),('B3','先週','庭で','使った','道具','を今日磨いた。')]:
 for has in [True,False]:
  modifier=time+(place if has else '')+verb;short=modifier[len(time):];quote=modifier+noun+main;k=cid+('-place' if has else '-no-place');n=copy.deepcopy(q);d=json.loads(n['messages'][1]['content']);d.update(sourceId=cid,quote=quote,candidateQuotes=[modifier,short],selectionTargetId=cid.lower()+'001');d['nounMentions']=[{'mentionId':d['selectionTargetId'],'coreQuote':noun,'start':len(modifier),'end':len(modifier)+len(noun)}]
  assert quote[:len(modifier)]==modifier;assert quote[len(modifier):len(modifier)+len(noun)]==noun
  for c in d['candidateQuotes']:assert quote.count(c)==1
  n['messages'][1]['content']=json.dumps(d,ensure_ascii=False);n['format']['properties']['selectedQuote']['enum']=d['candidateQuotes'];requests[k]=n;gold[k]={'expectedQuote':modifier,'expectedSpan':[0,len(modifier)],'expectedRank':1};pre.append({'variant':k,'input':d,'expectedQuote':modifier,'expectedSpan':[0,len(modifier)]})
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold),('preflight.PRIVATE.json',pre)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['benchmark.mjs','run-temporary.py']:(out/f).write_bytes((src/f).read_bytes())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','preflight.PRIVATE.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('T1の場所句診断を別の3組で確認。昨日/棚に/置いた/皿、昨夜/机に/並べた/写真、先週/庭で/使った/道具。各組場所句有無の2条件、各1回計6回直列。候補は時間表現あり1位・なし2位の2件。主節時間表現は維持。場所句有無に応じた原文・候補・対象名詞位置・enum以外は同一。全入力・候補・期待値を事前固定しコードポイント照合。期待値は採点のみ。元の時間表現は連体修飾節内の動作の時点として採点。場所句省略で意味・長さ・自然さも変わるため単一原因の断定はしない。診断であり入力短縮を本体へ導入しない。\n')
print(json.dumps(pre,ensure_ascii=False,indent=2))

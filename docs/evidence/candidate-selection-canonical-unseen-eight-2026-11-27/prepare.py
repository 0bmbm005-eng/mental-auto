# coding: utf-8
from pathlib import Path
import json,hashlib
root=Path('/Users/kei/projects/mental-auto/docs/evidence');base=root/'candidate-selection-canonical-span-order-ab-2026-11-27';out=root/'candidate-selection-canonical-unseen-eight-2026-11-27';out.mkdir(exist_ok=False)
template=json.loads((base/'O1-control/request.json').read_text());req={};gold={};original={};groups={};cases=[]
items=[('T1','昨日箱に入れた本を今朝取り出した。','本',['箱に入れた','昨日箱に入れた','昨日箱に入れた本','入れた'],'昨日箱に入れた'),('T2','先週借りた辞書に挟まっていた手紙を今朝読んだ。','手紙',['辞書に挟まっていた','挟まっていた','先週借りた辞書に挟まっていた','先週借りた辞書に挟まっていた手紙'],'先週借りた辞書に挟まっていた'),('T3','昨夜、今朝届ける予定だった荷物を玄関に置いた。','荷物',['届ける予定だった','昨夜、今朝届ける予定だった','今朝届ける予定だった荷物','今朝届ける予定だった'],'今朝届ける予定だった'),('T4','私は、先に読んだ本ではなく、そのあと借りた本を昨日返した。','本',['借りた','そのあと借りた本','そのあと借りた'],'そのあと借りた'),('T5','😀昨日磨いた黒い靴を今朝箱に入れた。','靴',['黒い','昨日磨いた黒い靴','磨いた黒い','昨日磨いた黒い'],'昨日磨いた黒い'),('T6','明後日使う予定だった新しい鍋を昨夜洗った。','鍋',['新しい','使う予定だった新しい','明後日使う予定だった新しい鍋','明後日使う予定だった新しい'],'明後日使う予定だった新しい'),('T7','その後、先月直した古い時計を今朝机に置いた。','時計',['その後、先月直した古い','古い','先月直した古い時計','先月直した古い'],'先月直した古い'),('T8','私は、昨日棚にあった皿を洗い、今朝台所にあった皿をしまった。','皿',['昨日棚にあった','台所にあった','今朝台所にあった皿','今朝台所にあった'],'今朝台所にあった')]
for cid,text,noun,candidates,answer in items:
 pos=text.rindex(noun);mid=cid.lower()+'001';kept=[];mapping=[]
 for c in candidates:
  assert text.count(c)==1;s=text.index(c);e=s+len(c);excluded=s<pos+len(noun) and e>pos;mapping.append(dict(quote=c,start=s,end=e,excluded=excluded))
  if not excluded:kept.append(c)
 canonical=sorted(kept,key=lambda c:(text.index(c),text.index(c)+len(c)));r=json.loads(json.dumps(template));u=json.loads(r['messages'][1]['content']);u.update(sourceId=cid,quote=text,nounMentions=[dict(mentionId=mid,coreQuote=noun,start=pos,end=pos+len(noun))],selectionTargetId=mid,candidateQuotes=kept);r['messages'][1]['content']=json.dumps(u,ensure_ascii=False);r['format']['properties']['selectedQuote']['enum']=kept
 for mode,cands in [('control',kept),('canonical',canonical)]:
  q=json.loads(json.dumps(r));v=dict(u);v['candidateQuotes']=cands;q['messages'][1]['content']=json.dumps(v,ensure_ascii=False);q['format']['properties']['selectedQuote']['enum']=cands;name=cid+'-'+mode;req[name]=q;original[name]=r;start=text.index(answer);gold[name]=dict(expectedQuote=answer,expectedSpan=[start,start+len(answer)],expectedRank=cands.index(answer)+1);groups[name]=mode
  assert text[start:start+len(answer)]==answer;assert text[pos:pos+len(noun)]==noun
 cases.append(dict(caseId=cid,quote=text,targetStart=pos,targetEnd=pos+len(noun),candidates=candidates,filterMapping=mapping,canonicalCandidates=canonical))
assert len(req)==16
for f,v in [('requests.json',req),('original-requests.json',original),('expected.PRIVATE.json',gold),('cases.json',cases),('preflight.json',dict(groups=groups,requests=16,allCasesFrozenBeforeInference=True,codepointsVerified=True,onlyCandidateAndEnumOrderChanges=True,modelSettingsSystemFixed=True,noRetries=True))]:(out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'DESIGN.txt').write_text('未見T1-T8、位置除外+APIのみenumの指定順対照と原文位置順統一版を各1回、計16件直列。指示・候補集合・モデル・生成設定・Schema制約内容固定。正解は除外/ソートに使わず採点専用。複数名詞・入れ子修飾・複合修飾・主節時間・絵文字・同名の別出現を含む。T3/T7/T8は統一後の正解が先頭ではない。T2は「先週」が借りた時点で、借りた辞書に挟まっていたという修飾全体に含める事前基準。失敗ケースを差替えない。全16件保存、追加試行なし。本体取り込みなし。\n')
bench=(base/'benchmark.mjs').read_text();start=bench.index(" const group=read('preflight.json')");end=bench.index(" const caseId=",start);bench=bench[:start]+bench[end:];(out/'benchmark.mjs').write_text(bench);(out/'run-temporary.py').write_text((base/'run-temporary.py').read_text());(out/'prepare.py').write_text(Path(__file__).read_text())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','original-requests.json','expected.PRIVATE.json','cases.json','preflight.json','DESIGN.txt']},indent=2)+'\n');print(out)

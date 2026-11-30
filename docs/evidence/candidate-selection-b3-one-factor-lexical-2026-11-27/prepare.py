# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');out=base/'candidate-selection-b3-one-factor-lexical-2026-11-27';out.mkdir(exist_ok=False);src=base/'candidate-selection-location-time-heldout-three-2026-11-27';template=json.loads((src/'requests.json').read_text())['B3-place'];requests={};gold={};pre=[]
for key,time,place,verb in [('baseline','先週','庭で','使った'),('time','昨日','庭で','使った'),('place','先週','室内で','使った'),('verb','先週','庭で','洗った')]:
 full=time+place+verb;short=place+verb;quote=full+'道具を今日磨いた。';q=copy.deepcopy(template);d=json.loads(q['messages'][1]['content']);d['quote']=quote;d['candidateQuotes']=[full,short];d['nounMentions'][0]['start']=len(full);d['nounMentions'][0]['end']=len(full)+2
 assert quote[len(full):len(full)+2]=='道具'
 for c in d['candidateQuotes']:assert quote.count(c)==1
 q['messages'][1]['content']=json.dumps(d,ensure_ascii=False);q['format']['properties']['selectedQuote']['enum']=d['candidateQuotes'];k='B3-'+key;requests[k]=q;gold[k]={'expectedQuote':full,'expectedSpan':[0,len(full)],'expectedRank':1};pre.append({'variant':k,'quote':quote,'candidates':[full,short],'expectedQuote':full,'expectedSpan':[0,len(full)]})
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold),('preflight.PRIVATE.json',pre)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['benchmark.mjs','run-temporary.py']:(out/f).write_bytes((src/f).read_bytes())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','preflight.PRIVATE.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('B3の単一要素置換診断。元先週庭で使った道具を今日磨いた。に対し、時間語先週→昨日、場所句庭で→室内で、動詞使った→洗ったを各独立に置換し、元文を含め4条件各1回直列。すべて2候補、時間保持候補1位。原文・候補・名詞位置・enumの対応箇所だけ変更。指示・モデル・生成設定・Schema構造・対象ID・対象名詞と主節は固定。送信前に期待値とコードポイント範囲を固定。期待値は採点のみ。長さ・意味・語彙自然さの変化も伴うため、一般因果の断定や本体への変更は行わない。追加試行なし。\n')
print(json.dumps(pre,ensure_ascii=False,indent=2))

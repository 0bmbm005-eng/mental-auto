# coding: utf-8
import pathlib,json,hashlib
p=pathlib.Path(__file__).resolve().parent
cases=[
('昨夜戸棚にあった湯飲みを昼に洗った。','湯飲み',['戸棚にあった','昨夜戸棚にあった','あった'],'昨夜戸棚にあった',-1),
('先月港で買った帽子を今朝干した。','帽子',['先月港で買った','買った','港で買った'],'先月港で買った',-1),
('明後日使う予定だった毛布を昨夜しまった。','毛布',['使う予定だった','予定だった','明後日使う予定だった'],'明後日使う予定だった',-1),
('先週預かった箱に入っていた時計を今朝調べた。','時計',['箱に入っていた','先週預かった箱に入っていた','入っていた'],'先週預かった箱に入っていた',-1),
('昨日、今夜読む予定だった雑誌を棚に置いた。','雑誌',['昨日、今夜読む予定だった','読む予定だった','今夜読む予定だった'],'今夜読む予定だった',-1),
('先週、翌月渡す予定だった封筒を机にしまった。','封筒',['渡す予定だった','翌月渡す予定だった','先週、翌月渡す予定だった'],'翌月渡す予定だった',-1),
('それから、一昨日磨いた銀の皿を包んだ。','皿',['それから、一昨日磨いた銀の','一昨日磨いた銀の','磨いた銀の'],'一昨日磨いた銀の',-1),
('そのあと、昨夜充電した電池を引き出しに戻した。','電池',['昨夜充電した','そのあと、昨夜充電した','充電した'],'昨夜充電した',-1),
('先に借りた鍵ではなく、それから使った鍵を翌日に返した。','鍵',['使った','それから使った'],'それから使った',-1),
('先に預かった荷物ではなく、そのあと届いた荷物を夕方開けた。','荷物',['そのあと届いた','届いた'],'そのあと届いた',-1),
('昨日机にあった筆箱を拭き、今朝棚にあった筆箱を夕方しまった。','筆箱',['棚にあった','昨日机にあった','今朝棚にあった'],'今朝棚にあった',-1),
('先週玄関にあった椅子を磨き、一昨日廊下にあった椅子を今日運んだ。','椅子',['一昨日廊下にあった','廊下にあった','先週玄関にあった'],'一昨日廊下にあった',-1),
('昨夜台所にあった箱を開け、今朝庭にあった箱を昼に片付けた。','箱',['昨夜台所にあった','今朝庭にあった','庭にあった'],'今朝庭にあった',-1),
('昨日修理した照明を点け、今朝買った照明を夜に取り付けた。','照明',['買った','昨日修理した','今朝買った'],'今朝買った',-1),
('先週台所で使った鍋を洗い、昨日庭で使った鍋をしまった。','鍋',['昨日庭で使った','台所で使った','先週台所で使った'],'先週台所で使った',0),
('白くて、薄い封筒を選んだ。','封筒',['薄い','白くて、薄い'],'白くて、薄い',-1),
('青い手袋を今朝しまった。','手袋',['青い手袋','青い','青い手袋を'],'青い',-1),
('軽くて、丈夫な鞄を買った。','鞄',['軽くて、丈夫な','丈夫な'],'軽くて、丈夫な',-1),
('今朝まで倉庫に置いていた看板を夕方運んだ。','看板',['倉庫に置いていた','今朝まで倉庫に置いていた','置いていた'],'今朝まで倉庫に置いていた',-1),
('来月まで保管する予定だった資料を昨日返した。','資料',['保管する予定だった','予定だった','来月まで保管する予定だった'],'来月まで保管する予定だった',-1)]
inputs={};gold={}
for i,(text,noun,candidates,expected,which) in enumerate(cases,1):
 k='U'+str(i).zfill(2);start=text.index(noun) if which==0 else text.rindex(noun);a=text.index(expected);assert text.count(expected)==1 and a+len(expected)==start
 for candidate in candidates:assert text.count(candidate)==1
 inputs[k]={'sourceId':k,'quote':text,'nounMentions':[{'mentionId':k.lower(),'coreQuote':noun,'start':start,'end':start+len(noun)}],'selectionTargetId':k.lower(),'spanConvention':'Unicode codepoints, zero-based, half-open','candidateQuotes':candidates};gold[k]={'expectedQuote':expected,'expectedSpan':[a,a+len(expected)],'expectedRank':candidates.index(expected)+1}
assert len({x['quote'] for x in inputs.values()})==20
(p/'inputs.json').write_text(json.dumps(inputs,ensure_ascii=False,indent=2)+'\n');(p/'expected.PRIVATE.json').write_text(json.dumps(gold,ensure_ascii=False,indent=2)+'\n');(p/'DESIGN.txt').write_text('14b思考ONの方式固定後、全回帰の実行中に未見20原文・候補順・期待値を事前固定。期間始点/期限、予定、入れ子、主動作時間除外、順序保持、同名詞の別出現、読点付き修飾、名詞除外を含む。候補範囲と対象範囲をコードポイント照合済み。既知の構造を参考に設計した合成文で一般精度を推定する独立標本ではない。一部の係り先には別の読みの余地があり、事前固定した読みへの一致で採点する。期待値は採点専用、結果を見た差替え禁止。全回帰66/66合格前は送信しない。新規生成はまだなし。\n');(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['inputs.json','expected.PRIVATE.json','DESIGN.txt']},indent=2)+'\n');print('20 inputs and gold spans fixed; no generation; full-regression gate required')

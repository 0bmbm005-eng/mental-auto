# coding: utf-8
import pathlib,json,copy,hashlib
b=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');src=b/'candidate-selection-structural-fallback-nine-2026-11-28';suite=b/'candidate-selection-structural-fallback-common43-2026-11-28';p=b/'candidate-selection-main-time-example-placement-ten-2026-11-28';p.mkdir(exist_ok=False);load=lambda d,f:json.loads((d/f).read_text());old=load(src,'requests.json');of=load(src,'fallback-requests.json');og=load(src,'expected.PRIVATE.json');sq=load(suite,'requests.json');sf=load(suite,'fallback-requests.json');sg=load(suite,'expected.PRIVATE.json');requests={};fallback={};gold={};audit=[]
example='例：原文「先週、翌日読む予定だった資料を机に置いた。」の対象「資料」について、候補が「先週、翌日読む予定だった」「翌日読む予定だった」「読む予定だった」の場合は「翌日読む予定だった」を選びます。「先週」は置いた時点なので除き、「翌日」は読む予定の時点なので残します。'
for case in ['T3','F2','T8','T1','T2','B3','I','M','F4','H1']:
 q=copy.deepcopy(sq['C038'] if case=='T3' else old[case]);f=copy.deepcopy(sf['C038'] if case=='T3' else of[case]);g=copy.deepcopy(sg['C038'] if case=='T3' else og[case]);source=json.loads(q['messages'][1]['content']);assert source['quote'][g['expectedSpan'][0]:g['expectedSpan'][1]]==g['expectedQuote']
 for arm,marker in [('control',None),('early','例：原文「先週、昨日使った道具を返した。」'),('late','候補順に意味はありません。')]:
  n=copy.deepcopy(q);nf=copy.deepcopy(f)
  if marker:
   for obj in [n,nf]:
    s=obj['messages'][0]['content'];assert example not in s and s.count(marker)==1;obj['messages'][0]['content']=s.replace(marker,example+marker)
   check=copy.deepcopy(n);check['messages'][0]['content']=check['messages'][0]['content'].replace(example,'');assert check==q
  key=case+'-'+arm;requests[key]=n;fallback[key]=nf;gold[key]=g
 audit.append({'caseId':case,'earlyMarker':'before all existing examples','lateMarker':'before candidate-order instruction','addedExample':example,'codepointsVerified':True})
for name,v in [('requests.json',requests),('fallback-requests.json',fallback),('expected.PRIVATE.json',gold),('diff-check.json',audit)]: (p/name).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for name in ['benchmark.mjs','selection-guard.mjs','run-temporary.py']:(p/name).write_bytes((src/name).read_bytes())
(p/'DESIGN.txt').write_text('主動作時間を外す別語彙例文の追加位置比較。T3/F2/T8/T1/T2/B3/I/M/F4/H1固定10件、control追加なし/early既存全例文の前/late既存例文の後の各1処理、計30処理直列。第1段/第2段の両指示に同じ例文を同じ位置に追加。原文/候補文言/順/他の指示/Schema/モデル/生成設定/2段処理固定。期待値は採点のみ、全条件を送信前固定。形式不正時の固定第2段は最大1回、意味上の誤選択や打切りでは送らない。追加文以外の同一性とコードポイントを確認。10/10かつ対照から退行なしの版のみ次の43件へ進む。複数通過時は事前優先late/earlyで1版のみ選ぶ。既知失敗に合わせた設計で一般精度の証明ではない。保存応答補正/結果差替えなし。本体/通常設定/commit/push変更なし。一時サーバー停止。\n');(p/'frozen-hashes.json').write_text(json.dumps({name:hashlib.sha256((p/name).read_bytes()).hexdigest() for name in ['requests.json','fallback-requests.json','expected.PRIVATE.json','selection-guard.mjs','DESIGN.txt','diff-check.json']},indent=2)+'\n');(p/'prepare.py').write_bytes(pathlib.Path(__file__).read_bytes());print('10 cases x 3 arms frozen')

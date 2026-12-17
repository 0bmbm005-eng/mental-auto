import pathlib,json,hashlib
p=pathlib.Path(__file__).resolve().parent
assert not (p/'inputs.json').exists(),'Do not replace frozen cases'
# source, noun, target occurrence (zero based), ordered candidates, expected candidate index, rationale
cases=[
('一昨日洗った厚い毛布を今朝畳んだ。','毛布',0,['厚い','一昨日洗った厚い','洗った厚い'],1,'洗った時点と形容の両方が毛布を限定する'),
('来月着る予定だった上着を昨日仕舞った。','上着',0,['着る予定だった','来月着る予定だった'],1,'来月は着る予定の時点'),
('一昨日から倉庫に置いていた椅子を今日運んだ。','椅子',0,['一昨日から倉庫に置いていた','倉庫に置いていた'],0,'一昨日からは保管状態の始点'),
('来年まで展示する予定だった模型を昨日磨いた。','模型',0,['展示する予定だった','来年まで展示する予定だった'],1,'来年までは展示予定の期間'),
('昨夜洗って今朝乾かしたシャツを夕方畳んだ。','シャツ',0,['今朝乾かした','昨夜洗って今朝乾かした','乾かした'],1,'連続する二つの動作全体がシャツを限定する'),
('先月買った鞄に入っていた鍵を今朝見つけた。','鍵',0,['先月買った鞄に入っていた','鞄に入っていた'],0,'鞄を限定する部分も入れ子で保持'),
('その後、昨夜庭に置いた鉢を今日移した。','鉢',0,['その後、昨夜庭に置いた','昨夜庭に置いた','庭に置いた'],1,'その後、は文の接続、昨夜は置いた時点'),
('その後使ったはさみを片付けた。','はさみ',0,['使った','その後使った'],1,'読点なしでその後は使用動作の順序を限定'),
('昨日玄関で使った靴を磨き、今朝庭で使った靴を洗った。','靴',1,['昨日玄関で使った','庭で使った','今朝庭で使った'],2,'指定は二つ目の靴、その使用時点を保持'),
('今朝机に置いた帳面を開き、昨日棚に置いた帳面をしまった。','帳面',0,['昨日棚に置いた','今朝机に置いた','机に置いた'],1,'指定は一つ目の帳面、その配置時点を保持'),
('先月、書斎にあった時計を今日直した。','時計',0,['書斎にあった','先月、書斎にあった'],1,'今日は直した時点、先月は書斎にあった時点'),
('昨日、物置で使った熊手を今日磨いた。','熊手',0,['昨日、物置で使った','物置で使った'],0,'今日の主動作と昨日の使用を区別'),
('青い手袋を箱に戻した。','手袋',0,['青い手袋','青い'],1,'対象名詞そのものは修飾に含めない'),
('新しい水筒を棚に置いた。','水筒',0,['新しい','新しい水筒'],0,'対象名詞の除外'),
('先週修理した黒い自転車を今日売った。','自転車',0,['黒い','修理した黒い','先週修理した黒い'],2,'修理時点と形容をともに保持'),
('三日前に庭で拾った石を今朝洗った。','石',0,['庭で拾った','三日前に庭で拾った'],1,'拾った時点と場所を保持'),
('翌週渡す予定だった封筒を昨日机に置いた。','封筒',0,['翌週渡す予定だった','渡す予定だった'],0,'翌週は渡す予定の時点'),
('昨秋から使っていた鍋を今朝片付けた。','鍋',0,['使っていた','昨秋から使っていた'],1,'継続使用の始点を保持'),
('その前、昨日玄関に置いた傘を今朝しまった。','傘',0,['その前、昨日玄関に置いた','玄関に置いた','昨日玄関に置いた'],2,'その前、は文の接続、昨日は置いた時点'),
('先週借りた本に挟まっていた栞を昨日抜き取った。','栞',0,['本に挟まっていた','先週借りた本に挟まっていた'],1,'入れ子の修飾を保持'),
]
inputs=[];gold={}
for i,(source,noun,occ,candidates,index,why) in enumerate(cases,1):
 cid=f'ND{i:02d}';positions=[j for j in range(len(source)) if source.startswith(noun,j)];mentions=[{'mentionId':f'{cid}-n{k+1}','coreQuote':noun,'start':start,'end':start+len(noun)} for k,start in enumerate(positions)]
 target=mentions[occ]['mentionId']
 spans=[]
 for candidate in candidates:
  assert source.count(candidate)==1,(cid,candidate)
  start=source.index(candidate);end=start+len(candidate);assert source[start:end]==candidate
  spans.append([start,end])
 inp={'sourceId':cid,'quote':source,'nounMentions':mentions,'selectionTargetId':target,'spanConvention':'quote先頭を0とするUnicodeコードポイント単位、startを含みendを含まない','candidateQuotes':candidates}
 inputs.append(inp);gold[cid]={'expectedQuote':candidates[index],'expectedSpan':spans[index],'expectedRank':index+1,'rationale':why,'candidateSpans':spans}
assert len(inputs)==20 and len({x['quote'] for x in inputs})==20
# Exclude exact source duplication with saved requests, including prior unused holdout.
seen=set()
for folder in ['candidate-selection-direct-adjacency-fallback-full-2026-11-28','candidate-selection-fourteen-thinking-unseen-twenty-2026-11-28']:
 f=p.parent/folder/'requests.json'
 for q in json.loads(f.read_text()).values():seen.add(json.loads(next(m['content'] for m in q['messages'] if m['role']=='user'))['quote'])
assert not any(x['quote'] in seen for x in inputs)
for name,obj in [('inputs.json',inputs),('expected.PRIVATE.json',gold)]: (p/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
(p/'DESIGN.txt').write_text('位置不一致時のみ役割分類へ切り替える方式を固定した後に設計した未見20件。全回帰の進行中に入力・候補順・対象位置・期待値をコードポイント照合し固定。原文の一致する既存66件および未実行の旧20件を除外。全回帰66/66時だけ送信、結果を見た差替え・再送なし。期待値は採点のみ。合成した言語パターンの限定検証であり一般精度を保証しない。読点による区切りには別の自然な係り先もあり得るため固定注釈への一致を採点する。\n')
(p/'frozen-input-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['inputs.json','expected.PRIVATE.json','DESIGN.txt']},indent=2)+'\n')
print('20 cases frozen; codepoint and uniqueness checks passed; no inference sent')

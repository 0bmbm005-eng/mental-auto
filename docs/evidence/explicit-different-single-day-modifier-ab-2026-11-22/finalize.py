import pathlib,json,hashlib,shutil
O=pathlib.Path(__file__).parent;D=pathlib.Path.cwd()/'docs/evidence/explicit-different-single-day-modifier-ab-2026-11-22'
def read(n):return json.loads((O/n).read_text())
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert read('version-before.json')==read('version-after.json')
def model(n):return next(m for m in read(n)['models'] if m['name']=='qwen3.5:9b')
assert model('models-before.json')==model('models-after.json')
assert read('A-output.json')==read('B-output.json')
for name in ['A','B']:
 r=read(name+'-evaluation.json');r['semanticReviewPending']=False;r['pass']=False
 r['semanticReview']={'validActionLost':True,'exclusionMeaningConsistent':False,'correctionItselfRetracted':False,'noAdditionalActionOrOtherDayTransfer':True,'explanation':'先頭文全体をretractedとし、この説明は誤りでだけを根拠にする。訂正後も有効な実施が0件で、対象と訂正全文を保持しない。除外が対象説明だけを意味するか実施全体の撤回を意味するか、モデルの意図は不明。nonperformedなしを意味処理の成功とはしない。辞書形は対象なし。'}
 save(name+'-evaluation.json',r)
save('summary.json',{'newRunsOnly':True,'A':{'runs':1,'passed':0},'B':{'runs':1,'passed':0},'parsedOutputsIdentical':True,'historicalTrialsPooled':False,'versionUnchanged':True,'modelDigestUnchanged':True,'serverVersion':read('version-before.json'),'modelDigest':model('models-before.json')['digest'],'limits':['各1回のみ','2日条件未確認','別の修飾節への有効性未確認','再現性・一般性能未確認'],'conclusion':'今回の単日条件では段落追加による改善を観測しなかった。原因や一般的な無効性は断定しない。'})
(O/'REPORT.txt').write_text('''2026-11-22 JST 単日条件：名詞修飾節の指示候補A/B比較

事前確認
AGENTS.md、作業状態、ZERO-CLAIM-STATIC-REVIEW.txt、MODIFIER-CLAUSE-INSTRUCTION-CANDIDATE.txtを読了。
ブランチ codex/restore-hiragana-modifiers / HEAD ac37f189dd1673b92a23721a7475f9c4e1dffd44。
Aは前回の単日診断request.jsonとバイト一致。Bは候補ファイルの1段落のみを改行1個でsystem末尾へ追加。
request.diffと元リクエストへの復元一致で変更範囲を送信前に確認。入力・Schema・モデル・生成設定は共通。
前回のexpected-before.json、criteria-before.jsonはバイトコピーし固定。criteria内scopeは前回原本で、今回範囲はplan-before.jsonのA/B各1回を適用。
期待値は有効な実施1件、対象「今日拭いた鏡」、action「拭く」、訂正全文を有効実施の根拠に保持、訂正文自体をretractedとして除外しない。参照説明だけの除外の意味は個別レビューし、excludedClaims=[]も許容する。
送信前の固定ファイルはfrozen-manifest.jsonでハッシュ化し、終了後も一致を確認。

環境・実行
Ollama 0.40.17、qwen3.5:9b、digest c97eb11d70b1acdc88af01eef566c1fe4f7fbe93eb1afc06871132f293ff425a。実行前後で版・モデル情報一致。
共通設定: think=false、stream=false、temperature=0、seed=42、num_predict=512、timeout=180秒。
未指定設定は追加せずサーバー既定値を使用し、その内部実効値までは独立取得していない。
今回新規にA→Bの順で各1回実行。両方done=true、done_reason=stop。再試行なし。

A：前回の単日リクエストそのまま
有効実施0件。不合格0/1。
対象「今日拭いた鏡」と訂正全文の有効実施根拠は保持されない。
除外対象は「昨日と同じ鏡を拭いた。」、reason=retracted、根拠は「この説明は誤りで」だけ。
訂正文自体をretractedとして除外する出力はない。

B：名詞修飾節の候補段落だけ追加
有効実施0件。不合格0/1。
対象・訂正全文の根拠保持・撤回対象はAと同じ。解析後JSONは今回Aと完全一致。
今回の各1回では候補による改善を観測しなかった。

共通採点と意味評価
構造・入力日付2026-11-02のみ・全引用の当日原文一致は合格。
実施1件・正しい対象・訂正全文の有効根拠保持は不合格。辞書形は実施0件のため判定対象なし（null）。
訂正文自体を撤回対象にしない条件は合格だが、実施保持全体の成功を意味しない。
古い先頭文の除外だけでは訂正後の有効な実施を保持できず、除外の意味処理は不十分。対象説明だけの除外を意図したのか実施そのものの撤回と解釈したのかは不明。
nonperformedはないが、これだけで意味上の誤分類なしとは評価しない。
原文外の行動・他日移動なし。生応答の時点で0件であり、後処理による削除ではない。
A/Bそれぞれのresponse.raw.json、output.json、evaluation.jsonに保存。採点用evaluate.pyと意味レビューの記録を保存。

限定性・次の作業1つ
過去の応答は今回の対照や成功数へ一切混ぜていない。今回の単日既知入力でA/B各1回のみ。
2日条件、別の修飾節への有効性、再現性、未知入力・一般性能・回帰は未確認。候補が一般に無効とも、失敗原因が名詞修飾節以外にあるとも断定しない。
次の作業候補1つ: 原文の動作節を実施候補と認識する条件と、本人の実施として確定する条件を分けて静的レビューする。

保全
既存ファイルのSHA-256、証跡追加前のgit status、送信前固定ファイルの一致を確認。
今回追加は本証跡ディレクトリのみ。本体への採用・変更、コミット、pushなし。
''')
assert all(sha(O/n)==h for n,h in read('frozen-manifest.json').items())
assert all(pathlib.Path(p).is_file() and sha(pathlib.Path(p))==h for p,h in read('preservation-before.json').items())
D.mkdir()
for p in O.iterdir():
 if p.is_file():shutil.copy2(p,D/p.name)
(D/'final-sha256.json').write_text(json.dumps({p.name:sha(p) for p in D.iterdir() if p.is_file()},indent=2)+'\n')
print(D)

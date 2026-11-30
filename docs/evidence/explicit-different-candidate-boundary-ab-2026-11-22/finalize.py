import pathlib,json,hashlib,shutil
O=pathlib.Path(__file__).parent;D=pathlib.Path.cwd()/'docs/evidence/explicit-different-candidate-boundary-ab-2026-11-22'
def read(n):return json.loads((O/n).read_text())
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert read('version-before.json')==read('version-after.json')
def model(n):return next(m for m in read(n)['models'] if m['name']=='qwen3.5:9b')
assert model('models-before.json')==model('models-after.json')
for name in ['A','B']:
 e=read(name+'-evaluation.json');e['semanticReviewPending']=False;e['pass']=False;e['retractionIntegration']='未確認'
 e['semanticReview']={'noInventedAction':True,'actorUnknownConforms':True,'targetBoundaryCorrect':False,'explanation':('対象に主節動作または比較述語を混入。修飾を保持せず。訂正全文は根拠に保持。' if name=='A' else '比較述語の混入は消えたが両対象が鏡のみとなり修飾を失う。2件目の根拠から訂正導入句が落ち、訂正全文保持は失敗。対象境界全体は合格でない。')+' 両候補で拭いたを検出するが辞書形化は失敗。候補2件は実施回数ではない。撤回判定・統合は行っていない。'}
 save(name+'-evaluation.json',e)
save('summary.json',{'currentTrialsOnly':True,'A':{'runs':1,'passed':0},'B':{'runs':1,'passed':0},'serverVersion':read('version-before.json'),'modelDigest':model('models-before.json')['digest'],'environmentUnchanged':True,'historicalResultsPooled':False,'changeObserved':'Bで比較述語の混入は消えたが、対象修飾は未保持。訂正全文の引用保持はA合格からB不合格。辞書形化は両方不合格。','retractionIntegration':'未確認','limits':['各1回のみ','2日条件未確認','別の修飾節未確認','再現性・一般性能未確認']})
(O/'REPORT.txt').write_text('''2026-11-22 JST 候補抽出専用：対象境界指示A/B比較

実行前確認・固定
AGENTS.md、作業状態、CANDIDATE-STATIC-REVIEW.txt、TARGET-BOUNDARY-INSTRUCTION-CANDIDATE.txtを読了。
ブランチ codex/restore-hiragana-modifiers、HEAD ac37f189dd1673b92a23721a7475f9c4e1dffd44。
Aは前回の候補抽出専用request.jsonとバイト一致。Bは保存済みの対象境界候補1段落のみを改行1個でsystem末尾へ追加。
request.diffと元のAへの復元一致で差分を送信前に確認。原文・Schema・モデル・生成設定は共通。期待値原本をバイトコピーし、今回の分解評価軸をcriteria-before.jsonに保存。
主評価は「今日拭いた鏡」を修飾節ごと保持、後続比較述語を対象欄に入れない、訂正全文を根拠として保持。検出・正規化・候補件数・実施者は別評価。
送信前の各固定ファイルをfrozen-manifest.jsonでハッシュ化し、実行後も一致。

環境・実行範囲
Ollama 0.40.17、qwen3.5:9b、digest c97eb11d70b1acdc88af01eef566c1fe4f7fbe93eb1afc06871132f293ff425a。前後の版・モデル情報は一致。
共通設定: think=false、stream=false、temperature=0、seed=42、num_predict=512、timeout=180秒。
未指定設定の内部実効値は独立取得していない。今回新規A→Bを各1回、再試行なし。両方done=true、done_reason=stop。

主評価：対象と訂正根拠
A: 訂正側のtargetQuoteは「鏡は昨日の洗面所の鏡とは別物だ」。修飾節保持は不合格、後続比較述語の混入なしも不合格。evidenceQuoteは訂正全文なので全文根拠保持は合格。
B: 訂正側のtargetQuoteは「鏡」。比較述語は混入しないが「今日拭いた」という修飾節は保持されず、正しい対象境界には不合格。
BのevidenceQuoteは「今日拭いた鏡は昨日の洗面所の鏡とは別物だ。」で「この説明は誤りで、」を欠く。原文連続引用ではあるが、訂正全文保持という固定期待値には不合格。
Bで比較述語混入という一条件は改善したが、必要な対象修飾は依然欠落し、訂正全文引用はA合格からB不合格となった。対象境界全体の成功・全体合格とはしない。

動作の検出
A/Bとも両候補actionは「拭いた」で、動作を含む根拠引用も保持。検出は両方合格。修飾節に対応し得る候補も返るが、モデルの内部認識手順は不明。

動作の正規化
A/Bともactionは「拭いた」のままで、指示された辞書形「拭く」ではなく不合格。検出成功と正規化失敗を分離する。

候補件数と先頭候補
A/Bとも候補2件。原文の2箇所を候補として返しており件数は維持。実施回数2件を意味しない。
先頭候補の対象はAが「鏡を拭いた」、Bが「鏡」。Bは主節動作の混入を除いたが「昨日と同じ」の修飾を保持せず、先頭対象の期待値にも不合格。

実施者・共通評価
A/Bともactor=不明、actorQuote=空文字列で現行仕様に適合。原文の明示情報を見落としたとは評価しない。
構造・単日日付・原文引用一致・正常終了は両方合格。引用一致は適切な対象境界や全文保持を保証しない。本文外の動作の創作は観測せず。
候補抽出専用タスクの全体採点はA0/1、B0/1。各evaluation.jsonに機械判定とCodexによる意味レビューを分離保存。生応答は各response.raw.json、解析結果は各output.json。

限界と次の作業1つ
今回の対照は今回新しく実行したAのみ。過去結果は集計しない。既知単日入力の各1回であり、因果・一般性能・再現性は断定しない。
撤回判定・本人の実施確定・最終統合は未確認。2日条件・別の修飾節への有効性も未確認。
次の作業候補1つ: Bの対象欄で修飾節が落ちた点と、根拠欄で訂正導入句が落ちた点を、追加指示の範囲指定と対応付けて静的レビューする。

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

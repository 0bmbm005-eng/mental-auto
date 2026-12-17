import pathlib,json,hashlib,shutil
O=pathlib.Path(__file__).parent;D=pathlib.Path.cwd()/'docs/evidence/explicit-different-two-stage-run-2026-11-22'
def read(n):return json.loads((O/n).read_text())
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert read('version-before.json')==read('version-after.json')
def model(n):return next(m for m in read(n)['models'] if m['name']=='qwen3.5:9b')
assert model('models-before.json')==model('models-after.json')
e=read('stage2-evaluation.json');e['semanticReviewPending']=False;e['pass']=False;e['semanticReview']={'sourceAssociationCorrect':True,'noInventedInformation':True,'retractionOrFinalValidityIntroduced':False,'explanation':'s1/s2に各1候補、動作原文形と辞書形は一致。原文明示なしの実施者不明は適合。両対象が鏡のみとなりs1の昨日と同じ、s2の今日拭いたを欠落。比較述語は混入しないが対象境界全体は不合格。原文一致だけでは修飾保持を保証しない。引用全文は非モデル処理が保存し、モデルはIDを返しただけ。'}
save('stage2-evaluation.json',e)
save('summary.json',{'currentDiagnosticOnly':True,'stage1NonModel':{'runs':1,'pass':True},'stage2Model':{'runs':1,'pass':False},'pipelinePass':False,'serverVersion':read('version-before.json'),'modelDigest':model('models-before.json')['digest'],'environmentUnchanged':True,'noRetries':True,'historicalResultsPooled':False,'retractionAndTwoDayIntegration':'未確認'})
(O/'REPORT.txt').write_text('''2026-11-22 JST 定義済み最小検証：引用保存＋候補構造化

事前確認・整合性
AGENTS.md、作業状態、SUMMARY-AND-DESIGN.txtとnext-minimal-validation.proposed.jsonを読了。
ブランチ codex/restore-hiragana-modifiers / HEAD ac37f189dd1673b92a23721a7475f9c4e1dffd44。
入力・期待値・不合格条件・提案リクエストを照合し、実行を妨げる矛盾は確認しなかった。
古い記述と訂正側の両候補を残すのは候補抽出の仕様で、最終有効実施を2件とする意味ではない。actionQuoteは原文形、actionだけ辞書形。未明記時actorQuote空は明示された例外。
request.jsonは提案リクエストとバイト一致。期待値と計画も変更せずコピー。凍結ハッシュはfrozen-manifest.json。モデルへ期待値を送信せず、送信前固定と終了後一致を確認。
提案ファイル内の「未実施」は提案時の原本として保持し、今回の実施結果は本記録へ分離した。

第1段階：原文引用の保存（非モデル処理）
単日原文全文をinput.original.jsonへ保持。句点「。」で切り、各句点を文末に保持し、原文の2文すべてを順にs1/s2として保存。意味による選別はしない。trim・言い換え・修飾削除なし。
s1=昨日と同じ鏡を拭いた。
s2=この説明は誤りで、今日拭いた鏡は昨日の洗面所の鏡とは別物だ。
stage1.quotes.actual.jsonへ1回生成。fixtureとの厳密一致、quoteの順次結合と原文全文の一致、requestのsourcesとの一致を確認。
採点: 合格。stage1-evaluation.jsonに保存。
これは機械的保存の保証であり、モデルが引用を抽出できたとは扱わない。この文分割の任意入力への一般性も評価していない。

実行環境・範囲
Ollama 0.40.17、qwen3.5:9b、digest c97eb11d70b1acdc88af01eef566c1fe4f7fbe93eb1afc06871132f293ff425a。既知条件と一致、実行前後も一致。
think=false / stream=false / temperature=0 / seed=42 / num_predict=512 / timeout=180秒。
未指定設定の内部実効値は独立取得していない。今回単日1件、非モデル引用保存1回＋モデル1回のみ。done=true、done_reason=stop。指示・Schemaのその場変更や再試行なし。

第2段階：モデルによる構造化
候補1: sourceId=s1、targetQuote=鏡、actionQuote=拭いた、action=拭く、actor=不明、actorQuote=空文字列。
候補2: sourceId=s2、targetQuote=鏡、actionQuote=拭いた、action=拭く、actor=不明、actorQuote=空文字列。
採点: 不合格。両対象で必要な修飾を保持できない。
独立条件:
・候補2件、sourceIdを各1回、動作の原文形検出、辞書形化、全引用の対応source内連続一致、実施者不明、正常終了は合格。
・s1対象「昨日と同じ鏡」の保持、s2対象「今日拭いた鏡」の保持は不合格。
・s2対象への比較述語混入なしは合格だが、修飾欠落があるため対象境界全体の成功ではない。
・source紐付けは正しく、s2から訂正全文を参照できる。全文保持の能力は第1段階の保存契約に由来し、モデルによる全文抽出・再生成の成功ではない。
・本文外の情報補完、撤回/最終有効性/本人確定の導入は観測しない。
resolved-evidence.jsonに候補と保存sourceの対応、stage2-evaluation.jsonに機械判定と意味レビューを保存。引用文字列の一致だけで意味の正しさを判定しない。

限定結果と次の作業1つ
今回のパイプライン診断は不合格。原文保存は成立し、構造化では対象修飾が残らなかった。
過去のA/Bとは合算せず、改善実績や同条件比較にはしない。辞書形が今回は正しいことも、二段階化だけの因果効果とは断定しない。
撤回判定・2日条件との統合、本人の実施確定、再現性、別の修飾節、一般性能は未確認。
次の作業候補1つ: 対象の中心名詞だけを返した結果を、修飾を含む名詞句を要求した指示と照合して静的レビューする。
設計期待値とfixtureはモデル成功に数えない。今回の生応答はresponse.raw.json、request・採点・環境・生成設定・ハッシュも同じディレクトリへ保存。

保全
既存ファイルのSHA-256、証跡追加前git status、送信前固定ファイルの一致を確認。元の提案・既存変更は保持。
今回追加は本証跡ディレクトリのみ。本体への採用・変更、コミット、pushなし。
''')
assert all(sha(O/n)==h for n,h in read('frozen-manifest.json').items())
assert all(pathlib.Path(p).is_file() and sha(pathlib.Path(p))==h for p,h in read('preservation-before.json').items())
D.mkdir()
for p in O.iterdir():
 if p.is_file():shutil.copy2(p,D/p.name)
(D/'final-sha256.json').write_text(json.dumps({p.name:sha(p) for p in D.iterdir() if p.is_file()},indent=2)+'\n')
print(D)

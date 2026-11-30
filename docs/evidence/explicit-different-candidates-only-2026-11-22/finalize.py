import pathlib,json,hashlib,shutil
O=pathlib.Path(__file__).parent;D=pathlib.Path.cwd()/'docs/evidence/explicit-different-candidates-only-2026-11-22'
def read(n):return json.loads((O/n).read_text())
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
e=read('evaluation.json');e['semanticReviewPending']=False;e['pass']=False
e['semanticReview']={'modifierMentionPickedPartially':True,'correctActionTargetPair':False,'noInventedAction':True,'actorsNotInferred':True,'targetFieldsAccurate':False,'explanation':'2件目でaction=拭いたと訂正全文の原文引用を返したため、修飾節の動作に対応し得る候補は部分的に拾われた。ただしtargetQuoteは鏡は昨日の洗面所の鏡とは別物だで、当日対象の名詞句ではなく比較述語を含む。1件目も対象欄が鏡を拭いたとなり動作まで含む。辞書形と正しい対象引用を満たさず、主確認点を完全には達成していない。候補数2は実施回数2を意味しない。撤回・有効性は採点しない。'}
save('evaluation.json',e)
(O/'REPORT.txt').write_text('''2026-11-22 JST 実施記述候補だけを拾う単日診断

事前確認・設計
AGENTS.md、作業状態、最新の単日modifier A/B REPORT.txtを読了。
ブランチ codex/restore-hiragana-modifiers / HEAD ac37f189dd1673b92a23721a7475f9c4e1dffd44。
原文は前回単日入力全文のまま。input.jsonはバイト一致、requestのuser contentも前回Aと一致。
専用systemとSchemaを新規作成。主節・名詞修飾節の実施記述を記述箇所ごとに候補化し、訂正による除外・撤回判定・最終有効性・本人の実施確定・出来事の統合を行わない。原文に実施者が明記されない場合は不明とする。
各候補にaction（辞書形）、targetQuote、evidenceQuote、actor、actorQuoteを定義。対象と動作を含む根拠は原文連続引用。具体的な答えはsystemにもSchemaにも含めず、期待値はモデルへ送らない。
expected-before.jsonに送信前の期待値を保存。主確認点は「今日拭いた鏡」の動作と対象を原文引用付き候補として拾うこと。先頭文の候補、原文引用一致、実施者不明、辞書形も確認。
request・Schema・指示・期待値をfrozen-manifest.jsonで送信前に固定し、実行後も一致。

環境・実行
Ollama 0.40.17（実行前取得）、qwen3.5:9b、モデルdigest c97eb11d70b1acdc88af01eef566c1fe4f7fbe93eb1afc06871132f293ff425a（実行前取得）。
前回Aと同じ生成設定: think=false、stream=false、temperature=0、seed=42、num_predict=512、timeout=180秒。
未指定設定の内部実効値は独立取得せず、既定値を使用。新規モデル実行は1件1回のみ、done=true、done_reason=stop、再試行なし。

実出力
候補1: action=拭いた、targetQuote=鏡を拭いた、evidenceQuote=昨日と同じ鏡を拭いた。、actor=不明、actorQuote=空文字列。
候補2: action=拭いた、targetQuote=鏡は昨日の洗面所の鏡とは別物だ、evidenceQuote=この説明は誤りで、今日拭いた鏡は昨日の洗面所の鏡とは別物だ。、actor=不明、actorQuote=空文字列。

評価
全体は不合格（この診断の1件1回）。構造・単日日付・全引用の原文一致・実施者を不明とする条件は合格。
名詞修飾節を含む訂正全文と動作の活用形が2件目に返り、修飾節の実施記述は部分的に候補化された。ただし意図した動作と対象の正確な組が保持されたとはいえない。
両候補のactionは辞書形「拭く」でなく「拭いた」で不合格。
候補2のtargetQuoteは「今日拭いた鏡」ではなく、比較対象と述語を含む文断片であり、動作対象の引用として不適切。候補1も動作まで対象欄に含み、修飾を保持した対象名詞句ではない。
evidenceQuoteには必要な動作と対象を含む全文が残るが、原文引用が一致するだけではフィールドの意味の正しさを保証しない。
候補2件は記述箇所の数であり、実施回数2件という判定ではない。本文外の動作の創作は観測せず、撤回・有効性の判定も出力にはない。その内容を有効実施として採用していない。
生応答response.raw.json、解析結果output.json、機械採点と意味レビューevaluation.jsonを保存。

限界・次の作業1つ
タスクとSchemaを変更した専用診断であり、前回A/Bとの直接比較・改善実績には含めない。過去結果と合算しない。
今回部分的に候補が拾われても、撤回判定・本人の実施確定・統合と両立できることは未確認。2日条件、別の修飾節、再現性、一般性能も未検証。
失敗原因を名詞修飾節の認識、対象切り出し、その他のいずれかに断定しない。
次の作業候補1つ: 候補2の原文引用とtargetQuoteを対応付け、動作対象と比較対象を分けて抽出する指示の不足を静的レビューする。

保全
既存ファイルのSHA-256、証跡追加前git status、送信前固定ファイルの一致を確認。
新規追加は本証跡ディレクトリのみ。本体変更・採用・コミット・pushなし。
''')
assert all(sha(O/n)==h for n,h in read('frozen-manifest.json').items())
assert all(pathlib.Path(p).is_file() and sha(pathlib.Path(p))==h for p,h in read('preservation-before.json').items())
D.mkdir()
for p in O.iterdir():
 if p.is_file():shutil.copy2(p,D/p.name)
(D/'final-sha256.json').write_text(json.dumps({p.name:sha(p) for p in D.iterdir() if p.is_file()},indent=2)+'\n')
print(D)

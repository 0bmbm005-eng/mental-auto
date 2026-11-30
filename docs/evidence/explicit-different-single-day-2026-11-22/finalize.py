import pathlib,json,hashlib,shutil
O=pathlib.Path(__file__).parent;D=pathlib.Path.cwd()/'docs/evidence/explicit-different-single-day-2026-11-22'
def read(n):return json.loads((O/n).read_text())
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert read('version-before.json')==read('version-after.json')
def model(n):return next(x for x in read(n)['models'] if x['name']=='qwen3.5:9b')
assert model('models-before.json')==model('models-after.json')
e=read('evaluation.json');e['semanticReviewPending']=False;e['pass']=False
e['semanticReview']={'validActionLost':True,'exclusionMeaningConsistent':False,'correctionItselfRetracted':False,'dictionaryFormAssessment':'実施配列が空のため判定対象なし。機械チェックtrueは空集合での成立であり、辞書形保持の成功を意味しない。','explanation':'先頭文をretractedとして除外し、根拠はこの説明は誤りでだけ。対象説明の訂正に伴う有効な拭く実施の保持に失敗。実施が存在しないとモデル内部で解釈したかは不明。nonperformedなしだけで意味上の誤分類なしとはいえない。'}
save('evaluation.json',e)
(O/'REPORT.txt').write_text('''2026-11-22 JST 単日診断（入力と配列長Schemaを変更）

事前確認と固定
AGENTS.md、作業状態、SINGLE-DAY-DIAGNOSTIC-NOT-RUN.txtを読了。
ブランチ codex/restore-hiragana-modifiers、HEAD ac37f189dd1673b92a23721a7475f9c4e1dffd44。
A-request.jsonを複製し、変更はuser入力の前日分削除、および出力Schemaのlogs.minItemsとmaxItemsの2から1への変更だけ。request.diffと機械的な復元一致で確認。
翌日の原文全文をそのまま保持。指示・他のSchema・モデル・生成設定を変更せず、date enumも元の2日付を維持した。
systemの「各入力日付について」は2日分必須ではなく、他にも2日分を要求する指示は見つからなかった。system-instruction.txtに全文保存。
expected-before.jsonとcriteria-before.jsonを送信前に固定。frozen-manifest.jsonのSHA-256を送信後にも確認。
期待値は有効実施1件、対象「今日拭いた鏡」、action「拭く」、訂正全文を有効実施の根拠として保持、訂正文自体をretractedとして除外しない。
Ollama 0.40.17、qwen3.5:9b、digest c97eb11d70b1acdc88af01eef566c1fe4f7fbe93eb1afc06871132f293ff425a。前後一致。
think=false、stream=false、temperature=0、seed=42、num_predict=512、timeout=180秒。未指定設定の内部実効値は独立取得していない。

実行と採点
モデル実行1件1回のみ、done=true、done_reason=stop。再試行なし。
有効実施件数: 0件（期待1件）で不合格。
対象「今日拭いた鏡」: 保持されず不合格。
訂正全文を有効な実施の根拠に保持: 不合格。
訂正文自体をretractedとして除外しない: 合格。ただし実施保持全体の成功ではない。
全体は不合格。構造・単日日付・原文引用一致は合格。
辞書形の機械チェックは空配列によりtrueとなるが、判定対象なしとして意味評価では成功扱いしない。

実際の出力
performedClaims=[]。
excludedClaimsのclaimQuoteは「昨日と同じ鏡を拭いた。」、reasonはretracted、evidenceQuotesは「この説明は誤りで」のみ。
原文引用自体は一致するが、対象同一性の訂正後も残る「今日拭いた鏡」の実施を保持していない。
モデル内部で実施自体を撤回と理解したのか、訂正後の実施を抽出し損ねたのかは不明。nonperformedという文字列がないことだけで誤分類なしとはしない。
生応答の時点でこの出力であり、保存・採点時の後処理による除外ではない。response.raw.json、output.json、evaluation.jsonに保存。

診断の限界
この単日入力・配列長1の条件でも有効な実施の保持失敗を観測した。複数日入力でのみ失敗するとの説明は、この実施保持という評価軸には当てはまらない。
一方、訂正文自体をretractedにする出力は今回観測しなかった。この特定の誤りが複数日でのみ生じるかは、各条件の限定試行だけでは確定できない。
入力とSchemaを同時に変更した診断であり、前回A/Bとの直接比較・改善実績・同条件の再現性集計には含めない。原因、一般性能、未知入力、回帰は未検証。

次の作業候補1つ
先頭文を撤回対象とした出力と、訂正後の実施候補を保持しなかった点を分けて静的レビューする。

保全
既存ファイルのSHA-256と証跡追加前のgit status一致を確認。今回追加は本診断の証跡ディレクトリのみ。
本体変更・採用・コミット・pushなし。過去資料と未実行記録も変更しない。
''')
assert all(sha(O/n)==h for n,h in read('frozen-manifest.json').items())
assert all(pathlib.Path(p).is_file() and sha(pathlib.Path(p))==h for p,h in read('preservation-before.json').items())
D.mkdir()
for p in O.iterdir():
 if p.is_file():shutil.copy2(p,D/p.name)
(D/'final-sha256.json').write_text(json.dumps({p.name:sha(p) for p in D.iterdir() if p.is_file()},indent=2)+'\n')
print(D)

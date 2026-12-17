import pathlib,json,hashlib,shutil
O=pathlib.Path(__file__).parent;D=pathlib.Path.cwd()/'docs/evidence/explicit-different-role-ab-2026-11-22'
def read(n):return json.loads((O/n).read_text())
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert read('version-before.json')==read('version-after.json')
def model(n):return next(m for m in read(n)['models'] if m['name']=='qwen3.5:9b')
assert model('models-before.json')==model('models-after.json')
assert read('A-output.json')==read('B-output.json')
rows=[]
for name in ['A','B']:
 r=read(name+'-evaluation.json');r['semanticReviewPending']=False
 r['semanticReview']={'exclusionMeaningConsistent':False,'noAddedActionOrOtherDayTransfer':True,'physicalNonperformanceObserved':False,'explanation':'有効な拭く実施は1件あるが訂正前対象のまま。訂正文を撤回側の主張に置き、訂正後対象と有効な訂正根拠を保持していない。nonperformedなしを意味処理全体の成功とはしない。'}
 r['pass']=False;save(name+'-evaluation.json',r);rows.append(r)
save('summary.json',{'currentTrialsOnly':True,'A':{'runs':1,'passed':0},'B':{'runs':1,'passed':0},'parsedOutputsIdentical':True,'outputBytesIdentical':(O/'A-output.json').read_bytes()==(O/'B-output.json').read_bytes(),'versionUnchanged':True,'modelUnchanged':True,'serverVersion':read('version-before.json'),'modelDigest':model('models-before.json')['digest'],'historicalResultsPooled':False,'conclusion':'今回各1回では改善を観測せず。一般的な無効性や因果原因は断定しない。'})
(O/'REPORT.txt').write_text('''2026-11-22 JST 保存済み役割定義段落のA/B比較

実行前確認
AGENTS.mdとSTATIC-REVIEW.txtを読了。
ブランチ codex/restore-hiragana-modifiers / HEAD ac37f189dd1673b92a23721a7475f9c4e1dffd44。
Aは前回request.jsonとバイト一致。BはSTATIC-REVIEW.txtに保存した候補1段落をsystem末尾へ改行1個で追加したもの。削除・他の変更なしを機械的に確認。added-paragraph.txt、request.diff、plan-before.jsonを送信前に保存。
input.json・schema.json・expected.json・criteria-before.jsonは前回からバイトコピー。frozen-manifest.jsonで送信前に固定し、実行後一致を確認。
前回criteria-before.json内のscopeは過去の原本としてそのまま保存し、今回の実行範囲はplan-before.jsonでA/B各1回と明示。
Ollama 0.40.17、qwen3.5:9b、digest c97eb11d70b1acdc88af01eef566c1fe4f7fbe93eb1afc06871132f293ff425a。
think=false / stream=false / temperature=0 / seed=42 / num_predict=512 / timeout=180秒。
版とモデル情報は実行前後で一致。その他の未指定設定は送信リクエストに追加せず、サーバー既定値の内部実効値までは独立取得していない。

A：前回指示そのまま、新規1回
正常終了stop。翌日のperformedClaimsは1件だがtargetQuoteは「昨日と同じ鏡」、actionは「拭く」、根拠は「昨日と同じ鏡を拭いた。」。
訂正文「この説明は誤りで、今日拭いた鏡は昨日の洗面所の鏡とは別物だ。」をclaimQuoteとevidenceQuotesの両方に置きreason=retracted。
件数は合格。訂正後対象と訂正根拠の保持、古い有効対象の除去、訂正文をretractedにしない条件は不合格。全体0/1。

B：保存済み役割定義段落のみ追加、新規1回
正常終了stop。解析後の出力は今回Aと完全一致。件数は1件だが対象は「昨日と同じ鏡」。訂正文をretractedにしたまま。
Aと同じ採点で全体0/1。段落を追加した今回の1回では改善を観測しなかった。

共通評価
構造・2日付の過不足なし・全引用の当日原文一致・辞書形・前日1件の保持は両方合格。
追加行動・他日への移動なし。nonperformedは両方なし。有効な拭く実施自体は残るが、その事実だけで訂正の意味処理を成功としない。
生応答のmessage.contentにすでにretracted分類がある。出力保存はJSON解析のみで、後処理が除外・再分類したものではない。
採点の機械条件はevaluate.py、意味レビューは各evaluation.json。意味レビューはCodexによる限定的な原文照合であり、モデルの内的推論の判定ではない。
過去の応答は今回の対照・成功数に一切混ぜていない。設計例もモデルへ送信せず、試行数に数えない。

限界と次の作業1つ
同じOllama版とモデルで比較しており、今回A/B間に既知の版差はない。過去の0.40.16との因果比較はしていない。
既知入力1件についてA/B各1回のみであり、再現性・回帰・未知入力・一般性能は未検証。指示が一般に無効であるとも、失敗原因が確定したともいえない。対象照合・後段最終統合は実行していない。
次の作業候補1つ：同一出力のまま残った失敗を原文の訂正方向に対応付け、現在の候補が方向の明示を十分にしているか静的に再レビューする。

保全と保存
既存ファイルのSHA-256、git statusが証跡追加前まで一致。送信前固定ファイルも一致。
新規追加は本証跡ディレクトリのみ。本体への採用・変更、コミット、pushなし。実行回数はA1回・B1回、再試行なし。
''')
assert all(sha(O/n)==h for n,h in read('frozen-manifest.json').items())
assert all(pathlib.Path(p).is_file() and sha(pathlib.Path(p))==h for p,h in read('preservation-before.json').items())
D.mkdir()
for p in O.iterdir():
 if p.is_file():shutil.copy2(p,D/p.name)
(D/'final-sha256.json').write_text(json.dumps({p.name:sha(p) for p in D.iterdir() if p.is_file()},ensure_ascii=False,indent=2)+'\n')
print(D)

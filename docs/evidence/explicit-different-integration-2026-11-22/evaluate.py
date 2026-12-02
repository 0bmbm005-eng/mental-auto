import pathlib,json,hashlib,subprocess,shutil
O=pathlib.Path(__file__).parent
B=pathlib.Path('/Users/kei/.codex/visualizations/2026/11/20/01a1f8da-a986-7b32-a555-4b8ca6ff7624')
def read(n): return json.loads((O/n).read_text())
def save(n,v): (O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
r=read('response.raw.json');v=json.loads(r['message']['content']);save('output.json',v)
scope={'__file__':str(O/'validator.py')};exec((B/'dictionary-v3-correction-scope-20261121/structural-validator.py').read_text(),scope)
scope['validate'](v,read('schema.json'))
texts={x['date']:x['content'] for x in read('input.json')['logs']}
quoteErrors=[]
for d in v['logs']:
 for kind,key in [('performedClaims','targetQuote'),('excludedClaims','claimQuote')]:
  for c in d[kind]:
   for q in [c[key]]+c['evidenceQuotes']:
    if not q or q not in texts[d['date']]:quoteErrors.append(q)
a,b=v['logs'];later=b['performedClaims'];excluded=b['excludedClaims']
checks={'schema':not scope['errors'],'dates':sorted(x['date'] for x in v['logs'])==sorted(texts),'quotes':not quoteErrors,'dictionaryForm':all(c['action']=='拭く' for d in v['logs'] for c in d['performedClaims']),'previousDayPreserved':a==json.loads((B/'explicit-different-output-review-20261121/human-authored-design-example.json').read_text())['logs'][0],'A_oneClaim':len(later)==1,'B_noOldTarget':all('昨日と同じ' not in c['targetQuote'] for c in later),'C_noPhysicalNonperformance':not any(c['reason']=='nonperformed' for c in excluded) and len(later)==1,'correctedClaimAndEvidence':len(later)==1 and later[0]['targetQuote']=='今日拭いた鏡' and texts['2026-11-02'].split('。',1)[1] in later[0]['evidenceQuotes'],'exclusionMeaningConsistent':False,'normalCompletion':r['done'] and r['done_reason']=='stop'}
preserved=all(pathlib.Path(p).is_file() and sha(pathlib.Path(p))==h for p,h in read('preservation-before.json').items())
frozen=all(sha(O/n)==h for n,h in read('frozen-manifest.json').items())
status=subprocess.check_output(['git','status','--porcelain=v1','-uall']);(O/'git-status-after.txt').write_bytes(status)
assert preserved and frozen and status==(O/'git-status-before.txt').read_bytes()
save('evaluation.json',{'newTrials':1,'pass':all(checks.values()),'checks':checks,'schemaErrors':scope['errors'],'quoteErrors':quoteErrors,'CInterpretation':'実施を有効主張に残しnonperformedもないため実施そのものの未実施扱いは観測せず。ただし訂正文をretractedとして除外しており、訂正の意味処理は不合格。','preserved':preserved,'frozen':frozen,'gitStatusUnchangedBeforeEvidenceSave':True,'baseline':'v3 A不合格/B不合格/C合格、今回 A件数合格/B不合格/C狭義合格、全体不合格維持','environmentDifference':'Ollama 0.40.16 -> 0.40.17。指示のみの因果比較ではない。','limits':['既知入力1件1回のみ','再現性・回帰・未知入力は未検証','対象照合・後段最終統合は未実行']})
report='''2026-11-22 JST explicit-different 統合判定指示の限定検証
ブランチ: codex/restore-hiragana-modifiers
HEAD: ac37f189dd1673b92a23721a7475f9c4e1dffd44
前回資料: /Users/kei/.codex/visualizations/2026/11/20/01a1f8da-a986-7b32-a555-4b8ca6ff7624/explicit-different-output-review-20261121/
REVIEW.txt・human-authored-design-example.json・HANDOFF.txtを読了。11月のvisualizations内で見つかった引き継ぎはこのHANDOFF.txtのみ。

目的: 実施候補最終化前の統合判定指示により、重複と古い対象の残存が消え、未実施誤分類が再発しないか確認。
期待値・Schema・入力・モデル設定はv3から維持。追加指示、差分、A/B/Cと共通基準、SHA-256を送信前に固定。
qwen3.5:9b / think=false / temperature=0 / seed=42 / num_predict=512 / timeout=180秒。
モデルdigest: c97eb11d70b1acdc88af01eef566c1fe4f7fbe93eb1afc06871132f293ff425a。
Ollamaは前回0.40.16、今回は0.40.17。この環境差により指示だけの効果とは断定できない。
実行は新規1件1回のみ、stopで正常終了。再試行なし。設計例はモデルへ送信せず、試行・成功に数えない。

結果: 全体不合格 0/1（過去系列とは別集計）。
A: 翌日1件で件数合格（v3は2件）。ただし正しい統合に成功したとはいえない。
B: 不合格。「昨日と同じ鏡」が有効対象に残る。
C: 実施自体を未実施とする出力は観測せず。nonperformedなし、有効な拭く実施は残る。
ただし訂正文全体をretractedとして除外しており、正しい対象と訂正根拠の保持・除外の意味整合は不合格。
構造・日付・当日引用一致・辞書形・前日1件の保持は合格。引用一致は意味の正しさを保証しない。

未解決: 訂正後の対象選択と訂正の意味処理。再現性・回帰・未知入力・後段の対象照合/最終統合は未検証。
次の作業1つ: 今回の生応答を原文と対応付け、訂正文をretractedにした判断が現行指示のどこで逆転し得るかを静的レビューする（追加モデル実行なし）。
既存ファイルと前回資料のSHA-256、git statusの一致を確認。本体変更・採用・コミット・pushなし。
今回の追加は本検証の証跡ディレクトリのみ。
'''
(O/'REPORT.txt').write_text(report)
D=pathlib.Path.cwd()/'docs/evidence/explicit-different-integration-2026-11-22'
D.mkdir()
for p in O.iterdir():
 if p.is_file():shutil.copy2(p,D/p.name)
print(json.dumps({'evidence':str(D),'checks':checks,'preserved':preserved,'frozen':frozen},ensure_ascii=False,indent=2))

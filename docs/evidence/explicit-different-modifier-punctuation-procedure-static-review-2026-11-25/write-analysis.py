# -*- coding: utf-8 -*-
"""Save static analysis and handoff only; no archived execution or evaluation calls."""
import pathlib,json,hashlib,subprocess
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('explicit-different-modifier-punctuation-procedure-2026-11-25');REPO=O.parents[2]
r=lambda p:json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def display(c):return {'I_prime':'I′','M_prime':'M′'}.get(c,c)
rows=r(O/'call-breakdown.json');calls=r(O/'calls-reconciled.json');audit=r(O/'audit.json');m=r(O/'M-version-comparison.json')
lines=['2026-11-25 JST 修飾範囲診断の静的分析・引き継ぎ','対象証拠: '+str(P),'今回の追加モデル実行0。本体変更0。元の実行・採点スクリプトは読んだだけで実行/importしていない。期待値・正式判定の変更なし。過去の合格や人工検証による補完なし。','\n【確認した資料・引き継ぎの所在】','AGENTS.md、git status、REPORT.txt、prepare.py/execute.py/common.py/finalize.py、plan.json、各cases入力・導出、全版別送信JSON、25件の未加工応答、各評価、集計、採否ゲート、結論、保存hashを確認。reviewed-files.jsonに読んだ資料とhash、calls-reconciled.jsonに実送信・raw・試行マーカーの絶対パスを記録。','元フォルダ内に独立したHANDOFF/引き継ぎファイルは存在しなかった。REPORT.txt・conclusion.json・regression-gate.json・regression-summary.jsonを既存の結論/未実施範囲の記録として確認した。今回HANDOFF.txtを新しい保存先に作成。','\n【25回の実行内訳の照合】','入力 | 版 | 段階 | 回数 | 台帳の呼出番号','--- | --- | --- | --- | ---']
for row in rows:lines.append(display(row['input'])+' | '+{'current':'現行自由抽出','experimental':'手順追加検証版'}.get(row['variant'],row['variant'])+' | '+{'stage1':'前段5分類','stage2':'後段自由抽出'}[row['stage']]+' | '+str(row['count'])+' | '+','.join(map(str,row['callNumbers'])))
lines+=['前段4回＋現行後段11回＋検証版後段10回＝25回。REPORTの読点比較表と版比較表でI/Mの現行結果が再掲されても、追加呼出として重複計上しない。','call-ledger.jsonの1～25、submission-attemptのglobalCallNumber/attempt=1/retries=0、送信JSON、transport、raw応答を1対1照合。25件すべて台帳finished・curlExitCode=0・HTTP 200・done=true・done_reason=stop。未加工応答のJSON内容は保存評価のactual（前段は導出結果のclassifications）と全件一致。追加実行・再採点なし。','api/tagsはモデル情報確認で生成25回には含めない。ファイルの保存/採点/引き継ぎ作成もモデル呼出ではない。モデル最大29回という上限と、計画最大28回は異なる。実行は25回で、条件付き回帰3回が未実施。','\n【入力・出所】','入力 | 原文 | 後段入力の出所','--- | --- | ---']
for case in ['I','I_prime','L','M','M_prime','N','O']:
 d=P/'cases'/case;g=r(d/'expected.PRIVATE.json');prov=r(d/'source-provenance.json');lines.append(display(case)+' | '+g['quote']+' | '+('保存済み後段入力の再利用（今回前段なし）' if prov['type']=='saved-stage2-input' else '今回前段1回の応答からID/位置を導出'))
lines+=['\n【Mの版別送信差分と実際の出力】','Mの入力は「そのあと使ったコップを片付けた。」。c002 コップ[7,10)、期待修飾「そのあと使った」[0,7)。','変更箇所はmessages[0].contentへの次の手順の挿入だけ。','「'+m['onlyAddedText']+'」','model=qwen3.5:9b、think=false、stream=false、temperature=0、seed=42、num_predict=512、format（既存mappings Schema）、messages[1].contentは不変。M各版の2回でも送信JSONは版内で同じ。保存済み後段inputの原文・nounMentions・spanConventionも同じ。','版 | 回数/台帳番号 | rawの修飾出力 | 期待範囲との正式判定','--- | --- | --- | ---','現行 | 2回/#9,#10 | {"mentionId":"c002","modifierQuotes":["そのあと使った"]}、引用[0,7) | 両回合格','検証版 | 2回/#20,#21 | {"mentionId":"c002","modifierQuotes":[]}、修飾引用なし | 両回不合格','M-system.diff.txtとM-version-comparison.jsonに差分、共通設定/input、4件のraw content、元期待値と正式判定を保存。対象の存在と引用の存在は別で、c002が残っていても空配列は期待する修飾抽出の成功ではない。','この固定Mでは、手順の追加以外をそろえたリクエストに対して出力差が保存されている。どの追加文言が寄与したか、内部で係り先をどう判断したか、他の文章にも同じ変化が起こるかは、この記録から断定できない。','\n【失敗・観察結果を分ける】','種類 | 入力/版 | 実際の引用・範囲 | 期待値/扱い','--- | --- | --- | ---','前置きを含む広い引用 | I 現行2回/検証版2回 | 「そのあと、昨日台所にあった」[17,30) | 期待「昨日台所にあった」[22,30)。各回正式不合格。余分な部分は[17,22)。','前置きを含む引用の観察 | I′ 現行2回 | 「そのあと昨日台所にあった」[17,29) | 読みが変わり得るため観察用。正式な修飾合否は付けない。Iと同じ失敗機序とは断定しない。','修飾全体の欠落 | M 検証版2回 | modifierQuotes=[] | 期待「そのあと使った」[0,7)。両回正式不合格。時間句だけを削った出力ではなく修飾全体が空。','修飾が空の観察 | M′ 現行2回 | modifierQuotes=[] | 読点挿入後の読みを固定していない観察用。正式な不合格へ変更しない。M検証版と同じ原因とは扱わない。','別入力での修飾欠落 | N 現行1回/検証版2回 | 箱c004[16,17)のmodifierQuotes=[] | 期待「棚にあった」[11,16)。すべて正式不合格。本c001[0,1)の空配列は期待どおりで箱の欠落を補わない。','I/I′の広い引用とM/M′の空配列は、出力上の異なる現象として扱う。前者が後者の原因、または同一の規則誤適用であるとの証拠はない。','\n【ID・位置保持と修飾成功は別】','後段21件すべてで送信名詞位置の原文スライス、IDの重複なし、rawのID網羅、保存評価のnounPositionsPass/idCoveragePassを確認した。これを21件の修飾成功には数えない。raw後段は名詞の数値位置を出力せず、位置の保持は送信inputとmentionId対応による照合である。','正式に採点対象の17件の後段は、現行7件中4件合格、検証版10件中4件合格。残るI′/M′計4件は観察用で分母にも合格数にも入れない。この集計を一般的成功率とは解釈しない。','I・Lの1つ目のコップは現行/検証版とも「今日洗っておいた」[0,8)を保持した。2つ目の失敗を1つ目やID保持の成功で相殺しない。','I′の前段c001「今日」は、固定期待値「その他」に対しrawは「時間」で、保存済みclassificationPass=false。物体ID導出はtrue。この不一致も原判定のまま残し、今回期待値を修正せず、後段の広い引用の原因説明には用いない。','\n【読点比較で観測できること】','・固定現行条件でIとI′はそれぞれ2回同じ引用を返し、どちらも「そのあと」に相当する原文部分を引用した。I′で読点を除いても観測上は前置きが引用から消えなかった。','・固定現行条件でMは2回とも「そのあと使った」[0,7)、M′は2回とも空配列だった。読点有無の対照で出力差が保存されている。','・M/M′は異なる原文に合わせて名詞位置と候補一覧も変わる。I′/M′は新しい前段応答から、I/Mは保存済み入力から後段inputを得ている。今回の後段は前段の時間ラベル全体を受け取らず、原文と選択された名詞のID/位置を受け取る。','・Oは現行/検証版とも「昨日、台所にあった」[0,9)を保持。少なくとも全例で読点を含む修飾が消えたわけではない。','\n【読点比較から断定できないこと】','読点だけが失敗の原因、読点を削除すれば修飾抽出が改善、検証版が時間表現を一般に削る、内部で限定節と主動作を取り違えた、という一般的説明は確定できない。','I′/M′は読みの変化を許した観察用であり、合否期待値のあるI/Mと同じ意味を固定した対照ではない。各入力2回の一致も未知入力での再現性・汎化の証明にはならない。検証版Mの空配列と現行M′の空配列は同じ出力形だが、指示変更と原文変更という異なる比較である。','\n【採否と回帰の記録】','検証版は採用条件未達。I=0/2、N=0/2、M=0/2、L=2/2、O=2/2。条件は全対象の引用・ID/位置保持・I/Lの第1修飾まで含む全件成立なので、検証版を次の候補に残さない。','E・G・Hは回帰未実施。各回帰フォルダには条件未達のstop-reasonだけがあり、この実験の送信・試行マーカー・raw応答は存在しない。ケースの保存済みtemplate/期待値が存在しても実行証拠ではない。過去のE/G/Hの合格、候補選択診断、人工検証で今回の未実施を補完しない。','\n【次回に切り分ける診断：提案は1つのみ】','Mを対象に、引用生成とは切り離して「そのあと」が直接かかる動詞を答える限定診断を提案する。現行相当と手順追加相当を対照し、修飾節の動詞「使った」への対応を言語化できるかを観察する、という1案だけ。','狙いは、Mの空配列だけでは分からない係り先の回答と引用生成の差を分けて観測すること。回答で係り先を言語化できてもモデル内部の判断過程が証明されるわけではない。次回の診断結果で今回の正式不合格を遡って変更しない。','今回は提案に留め、追加プロンプト・Schema・期待値・実行用コード・試行計画は作らず、モデルも実行しない。','\n【保存と保全】','元証跡と正式採点は不変。今回の解析ファイルは新フォルダのみ。保全結果はpreservation-result.json、元フォルダ全ファイルの前後hashはsource-evidence-hashes.before.json/after.jsonを参照。今回のcommit・pushなし。']
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n')
handoff='''2026-11-25 JST 静的分析の引き継ぎ

元証拠フォルダ:
'''+str(P)+'''

今回の分析:
'''+str(O/'REPORT.txt')+'''

実施済み（今回）:
・モデル実行0。本体変更0。元の実行/採点スクリプトは読んだだけで実行/importせず、正式判定/期待値を変更していない。
・25回を台帳、試行マーカー、送信JSON、transport、raw、保存評価で1対1照合。前段4＋現行後段11＋検証版後段10。
・Mの差はsystemへの指定手順の追加のみ。入力/設定/Schemaは同じ。現行2回は「そのあと使った」、検証版2回は空配列。
・ID/位置保持を修飾成功とは数えていない。

結論を維持:
・検証版は採用条件未達。E/G/Hの回帰は未実施。過去の合格/人工検証で補完しない。
・Iは期待より広い引用で正式不合格。I′は前置きを含む観察結果で、正式修飾判定は付けない。
・M検証版は修飾全体が空で正式不合格。M′現行版も空だが観察用で、同一原因を仮定しない。
・I′の前段「今日」の固定期待「その他」/実際「時間」の不一致も原判定のまま。後段の原因には結びつけない。
・読点の一般的効果、失敗機序、内部の係り先判断を断定しない。

次回提案（1つだけ、未設計・未実行）:
Mについて、引用生成と切り離した「そのあと」が直接かかる動詞の回答を、現行相当/手順追加相当で観察する限定診断。係り先の回答と引用生成の差を切り分けるための案であり、内部過程の証明ではない。
今回は新しい診断プロンプト、Schema、期待値、試行計画、実行コードを作っていない。この提案は実行済み結果でも実行開始の指示でもない。

参照:
call-breakdown.json / calls-reconciled.json: 25回の内訳と原証拠パス
M-system.diff.txt / M-version-comparison.json: Mの版差・入力・raw・正式判定
raw-response-summary.json: 後段21件の実出力と原判定
reviewed-files.json / audit.json: 静的照合対象・結果
preservation-result.json / manifest-sha256.json: 保全・保存hash

元フォルダには独立したHANDOFFファイルがなかったため、既存REPORT・結論・採否ゲート・未実施回帰記録を確認してこの引き継ぎを新規保存した。
commit・pushなし。
'''
(O/'HANDOFF.txt').write_text(handoff)
sourcebefore=r(O/'source-evidence-hashes.before.json');sourceafter={str(f.relative_to(P)):hashlib.sha256(f.read_bytes()).hexdigest() for f in P.rglob('*') if f.is_file()};save(O/'source-evidence-hashes.after.json',sourceafter);assert sourcebefore==sourceafter
before=r(O/'preservation-before.json');after={'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO).decode(),'diffHash':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'],cwd=REPO)).hexdigest(),'indexHash':hashlib.sha256(subprocess.check_output(['git','diff','--cached'],cwd=REPO)).hexdigest(),'status':subprocess.check_output(['git','status','--short'],cwd=REPO).decode()};save(O/'preservation-after.json',after);preserved=all(before[k]==after[k] for k in ['head','diffHash','indexHash']);assert preserved;save(O/'preservation-result.json',{'sourceEvidenceByteAndInventoryUnchanged':sourcebefore==sourceafter,'headDiffIndexUnchanged':preserved,'newModelCalls':0,'sourceCallLedgerUnchanged':True,'expectationsAndFormalJudgmentsUnchanged':True,'noArchivedScriptExecuted':True});save(O/'manifest-sha256.json',{str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json'});print('Saved',O/'REPORT.txt',O/'HANDOFF.txt');print('Source hashes/inventory and HEAD/diff/index preserved')

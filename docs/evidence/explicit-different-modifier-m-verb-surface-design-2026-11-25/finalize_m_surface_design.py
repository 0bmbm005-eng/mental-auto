from pathlib import Path
import json,hashlib,subprocess,shutil
O=Path('/tmp/mental-auto-m-verb-surface-design-2026-11-25');R=Path('/Users/kei/projects/mental-auto');E=R/'docs/evidence';S=E/'explicit-different-modifier-m-relation-v2-four-trials-2026-11-25'
def save(n,v):
 p=O/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
a=json.loads((O/'requests/surface-baseline.json').read_text());b=json.loads((O/'requests/surface-procedure.json').read_text());schema=json.loads((O/'schema.json').read_text());g=json.loads((O/'PRIVATE/expectations.json').read_text());tests=json.loads((O/'evaluator-check.json').read_text());assert tests['allPass'] and len(tests['tests'])==24
assert a['format']==b['format']==schema and a['messages'][1]==b['messages'][1]
for k in a:
 if k!='messages':assert a[k]==b[k]
for label,v in [('baseline',a),('procedure',b)]:
 old=json.loads((S/f'trials/relation-{label}-1/sent.request.json').read_text());assert v['messages'][1]==old['messages'][1];assert all(v[k]==old[k] for k in ['model','think','stream','options'])
 assert '使った' not in v['messages'][0]['content'] and '使った' not in json.dumps(v['format'],ensure_ascii=False)
 assert json.loads(v['messages'][0]['content'].split('\n出力Schema:\n')[1])==schema
assert g['quote'][4:7]==g['provisionalExpectedSurface']
save('DESIGN.txt','''動詞表層だけで係り先を回答するM限定診断（1案、モデル未実行）
目的: 既存4件のspan回答から区別できない動詞語句の回答と座標化の問題を、表層回答という別タスクで観察する。内部過程や旧失敗の原因を証明するものではない。
比較元: 保存v2の実送信relation-baseline-1とrelation-procedure-1（comparison-sources/、原パスはreviewed-files.json）。旧結果は0.40.18内の4件。baselineは元自由抽出の現行指示に由来するが係り先タスクに変換済み。procedureは採用見送り指示由来で、採用済みの現行ではない。
変更: 出力nounSpan/temporalSpan/verbSpanを全削除し、mentionId/verbSurfaceだけにする。数値位置の回答・位置整合採点を外し、原文表層の文字列/境界/一意な出現を検査する。verbSurface=nullは不明で成功ではない。数値位置を出さないが入力の名詞識別用位置は変更せず維持する。位置出力成功と名詞ID保持を混同しない。
両条件共通でSURFACE-RULESの境界規則を明確化。procedureだけ既存の限定節/主動作を確認する2文を残す。原文/user/モデル/think/stream/optionsは保存条件と同じ。新しい副作用として出力フィールド/タスク/指示詳細も変わるため「数値位置だけ」の純粋な因果実験とは呼ばない。
正解分離: system/Schemaに具体的正解動詞・候補・正解例・正解位置を載せない。原文userに語が存在することは入力データであり正解ラベルではない。PRIVATEに仮固定期待と述語/除外範囲台帳を保存。原文・期待読みを救済目的で変更しない。
採点: 構造/ID/原文内文字列/表層境界/仮固定読みの意味一致/出現一意性/無条件意味判定を分ける。確認済み述語全体なら境界合格で、別述語なら仮固定読みでは意味不一致。助詞混入/途中切れでは境界失敗を記録し、どの動詞を意図したか推測せず意味は不明。未登録の範囲で分離不能なら不明。同表層複数出現では特定出現対応不明。一般形態解析は実装していない。
今回の実行可否: BLOCKED_EXPECTED_READING_AMBIGUITY。局所的な期待読みは旧値と整合するが、文頭時間句の広い読みを原文単独で排除できる根拠が未確定。境界規則は明文化できたが、期待係り先の用法曖昧さは解消できていない。人工正答の文字列一致を曖昧さの解決と扱わずモデル送信前停止。
次回の内訳: 条件が解消された保存版を別途固定できた場合の予定上限4回（surface-baseline-1→surface-procedure-1→surface-baseline-2→surface-procedure-2）。現状態では実行可能0回。この4回を自動的に解禁しない。未解消のまま実行依頼が来ても停止。最大回数の増加・再試行・追加ケースなし。
評価対象外: 位置出力/保持、名詞修飾引用生成、必要修飾保持、前置き混入。動詞のverbSurface回答を、名詞修飾全体の引用成功に数えない。
限界: 表層回答でも語句の想起・境界選択の問題があり、成功しても過去座標ミスの原因を証明しない。今回モデル/環境実測は行わず保存測定0.40.18のみ参照。過去0.40.17と合算しない。旧検証版採用見送り・E/G/H回帰未実施・旧正式判定を維持。
''')
save('execution-plan.json',{'status':'BLOCKED_EXPECTED_READING_AMBIGUITY','modelCallsThisTask':0,'executableCallsNow':0,'plannedMaximumFutureCalls':4,'order':['surface-baseline-1','surface-procedure-1','surface-baseline-2','surface-procedure-2'],'stage1Calls':0,'modifierExtractionCalls':0,'regressionCalls':0,'retries':0,'connectTimeoutSeconds':5,'perCallTimeoutSeconds':180,'endpoint':'http://127.0.0.1:11434/api/chat','stopBeforeRun':['expected reading ambiguity unresolved (currently true)','surface morphology/inventory ambiguous or incomplete','same verb surface maps to multiple occurrences without occurrence-identifying answer','request/schema/evaluator/private gold/reference hash mismatch','synthetic checks failure','model digest/settings mismatch or environment change not handled by frozen plan','no future execution request or no separately fixed resolution of current blocker'],'duringRunStopAll':['Ollama unavailable','model identity mismatch','unhandled evaluation ambiguity'],'individualFailNoRetryContinue':['HTTP error or per-call timeout after connection','invalid/duplicate JSON or schema','clear surface violation or conditional mismatch'],'noAutomaticUnblock':True,'privateGoldMustNeverBeSent':True,'environment':'use saved qwen3.5:9b digest c97eb11d70b1acdc88af01eef566c1fe4f7fbe93eb1afc06871132f293ff425a and settings; future version/digest remeasurement required; current task made no measurement'})
save('preflight-result.json',{'designOnly':True,'modelCalls':0,'syntheticTests':24,'allSyntheticTestsPass':True,'requestsGoldSchemaAligned':True,'answerNotInSystemOrSchema':True,'numericalOutputRemoved':True,'sameSurfaceMultipleOccurrencesNotCountedAsOccurrenceSuccess':True,'unresolvedAmbiguities':['M expected reading not uniquely supported by saved context'],'executionAllowed':False,'status':'STOP_BEFORE_MODEL_SUBMISSION','allPlannedTrialsUnsent':True,'expectationNotChangedForRescue':True,'syntheticPassNotModelSuccess':True})
save('REPORT.txt','''2026-11-25 JST M動詞表層回答診断の設計

保存済み提案1案を具体化。AGENTS.md/git status、静的分析REPORT/HANDOFF/用法根拠と参照証跡、v2実送信/応答/評価器記録を確認。旧証跡不変。本体/モデル/ネットワーク実測/commit/pushなし。

設計・境界規則・両条件のリクエスト・Schema・旧実送信からの差分を保存。動詞語幹/活用語尾/助詞を介さない助動詞列は末尾まで含み、助詞で区切る。具体的正解をsystem/Schemaに含めず、PRIVATEのみに期待値・用法根拠・不合格条件・述語/除外範囲台帳を保存。原文入力は変更せず、回答から数値位置だけでなくその出力フィールドを削除したため、課題/Schema/採点も変化する点をDESIGN.txtに明記。

人工応答24件を検証し全て予定判定。仮固定正解、別の完全動詞、助詞混入、末尾欠落、両方の境界問題、余分な説明（文字列/キー/後続文/コードフェンス）、必須欠落、不正構造/型、旧span項目、回答重複、同値/矛盾キー重複両順、null、辞書形化、空白追加、未知ID、同表層複数出現を含む。未加工JSONを重複キー拒否で読む。trim/修復/部分救済は行わない。人工表層重複文は評価器検査だけで新モデル入力ケースではない。

仮固定正解と別動詞の両方は完全な表層なら境界合格として区別する。仮固定読みの意味一致は前者true/後者false。助詞混入/途中切れは境界不合格でも意図した動詞は推測せず意味不明。同表層が複数なら、文字列一致でも出現対応不明。位置出力がないため名詞/動詞数値位置の保持を成功計上しない。名詞ID保持も意味判定を免除しない。

重要: 期待係り先の用法に残る曖昧さは未解消。旧期待の局所的読みは整合するが、保存文脈だけでは文頭時間句の広い読みを一意に排除できない。正解に都合よく指示や原文を変えて限定せず、代替正解も追加しない。従って状態はBLOCKED_EXPECTED_READING_AMBIGUITY。仮固定正解を返す人工応答でも無条件semanticMatch/overallはnull、モデル成功ではない。

次回予定は4回上限、baseline-1→procedure-1→baseline-2→procedure-2、再試行なし、connect5秒/各180秒。ただし現在は実行可能0回、全4件未送信。曖昧さの解消を別途確認して保存版を固定するまでは、実行依頼があっても送信前停止。execution-plan.jsonを参照。実行コードは作成していない。

今回の設計で語句回答と座標回答の違いは観察可能になるが、原文読み・出現対応・タスク変更の限界があり、旧失敗原因や指示効果や再現性を証明しない。保存環境0.40.18と過去0.40.17は区別し、今回は版/digestを再測定していない。

旧期待値・正式判定・旧検証版採用見送り・E/G/H回帰未実施を維持。人工確認をモデル成功数に含めない。保全はpreservation-result.jsonとhash参照。
''')
save('HANDOFF.txt','''M動詞表層だけの回答診断1案を設計。モデル実行0、全4予定試行未送信。
最優先: 現状態はBLOCKED_EXPECTED_READING_AMBIGUITY。局所的な旧期待読みは整合するが原文単独の広い読みの曖昧さが未解消。人工検査通過で解除しない。実行前停止を維持。
資料順: DESIGN.txt/SURFACE-RULES.txt → comparison-sources/diffs/requests/schema → PRIVATE期待値/根拠/失敗条件 → evaluator.py/check_evaluator.py/evaluator-check.json → preflight-result/execution-plan。
数値位置出力を全削除、動詞表層は語幹+活用語尾+助詞を挟まない助動詞列。助詞で区切る。具体的正解はsystem/Schemaにない。旧入力は位置指定込みで保持するが、位置保持は新応答では採点不可。
24人工応答は予定どおり。別の完全動詞と境界違反を区別し、推測不能な意味は不明。複数同表層出現の文字列一致は出現対応成功にならない。正解に寄せる修復/救済なし。
次回の予定上限4回/固定順/再試行0はexecution-plan参照。解消済みの保存版を固定しない限り実行可能0回。今回実行コードなし。期待値変更/代替正解追加で旧結果を救済しない。
旧証跡・正式判定・採用見送り・E/G/H回帰未実施は不変。本体/モデル/commit/pushなし。
''')
# Preserve build and verification scripts for review, without creating a model runner.
for p in ['/tmp/build_m_surface_design.py','/tmp/finalize_m_surface_design.py']:shutil.copyfile(p,O/Path(p).name)
before=json.loads((O/'preservation-before.json').read_text());git=lambda *a:subprocess.check_output(['git',*a],cwd=R)
assert before['head']==git('rev-parse','HEAD').decode().strip() and before['diffSha256']==hashlib.sha256(git('diff','--binary','HEAD')).hexdigest() and before['indexSha256']==h(R/'.git/index')
old=json.loads((O/'old-evidence-hashes.before.json').read_text());assert all(h(Path(k))==v for k,v in old.items())
save('preservation-result.json',{'oldEvidenceUnchanged':True,'headDiffIndexUnchanged':True,'modelCalls':0,'allPlannedTrialsUnsent':True,'formalJudgmentsUnchanged':True,'sourceChanges':0,'commitPush':False})
save('manifest-sha256.json',{str(p.relative_to(O)):h(p) for p in O.rglob('*') if p.is_file() and p!=O/'manifest-sha256.json'})
print('Design saved; 24 artificial cases pass; blocked unresolved reading; model0')

from pathlib import Path
import json,hashlib,subprocess,shutil
O=Path('/tmp/mental-auto-m-relation-v2-four-trials-2026-11-25');R=Path('/Users/kei/projects/mental-auto');F=O/'frozen-v2'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,v):
 p=O/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,indent=2)+'\n')
ledger=json.loads((O/'actual-call-ledger.json').read_text());evs=json.loads((O/'trial-evaluations.json').read_text());plan=json.loads((F/'execution-plan.json').read_text());assert [x['trial'] for x in ledger]==plan['order'] and len(ledger)==4
pin=json.loads((O/'runtime-pin.json').read_text());assert pin['evaluatorSha256']==h(F/'evaluator.py') and pin['pipelineSha256']==h(O/'response_pipeline.py')
for k,v in pin['requestSha256'].items():assert h(F/'requests'/f'{k}.json')==v
before=json.loads((O/'environment.before.json').read_text());afterV=json.loads((O/'version.after.raw.json').read_text());tags=json.loads((O/'tags.after.raw.json').read_text());afterM=next(x for x in tags['models'] if x['name']=='qwen3.5:9b');assert afterM['digest']==before['model']['digest'] and afterV==before['ollama']
save('environment-comparison.json',{'beforeVersion':before['ollama'],'afterVersion':afterV,'digestBefore':before['model']['digest'],'digestAfter':afterM['digest'],'unchangedDuringRun':True,'v2SavedVersion':'0.40.18','currentMatchesV2':True,'historicalMeasuredVersion':'0.40.17','historicalVersionDifference':True,'original25Version':'NOT_MEASURED','versionEqualityNotRequiredByV2Plan':True,'interpretation':'同一環境内の新baseline/procedureの回答差と、過去版の比較を分ける。過去は指示/Schema/タスクも異なり版だけの効果を識別できない。'})
rows=[];quote=json.loads((F/'PRIVATE/expectations.json').read_text())['quote']
for a,e in zip(ledger,evs):
 t=O/'trials'/e['trial'];req=F/'requests'/(e['trial'].rsplit('-',1)[0]+'.json');assert h(t/'sent.request.json')==h(req)
 tr=json.loads((t/'transport.json').read_text());assert tr['curlExitCode']==0 and tr['httpStatus']=='200'
 raw=json.loads((t/'message.content.raw.txt').read_text());s=raw['relations'][0]['verbSpan'];rows.append({'trial':e['trial'],'actualVerbSpan':[s['start'],s['end']],'actualQuote':quote[s['start']:s['end']],'expectedVerbSpan':[4,7],'expectedQuote':'使った','structure':e['structurePass'],'id':e['idRetention'],'nounPosition':e['positionRetention'],'timePosition':e['temporalPosition'],'attachment':e['attachmentJudgment'],'quoteGeneration':None,'necessaryModifierRetention':None,'prefixIntrusion':None,'overall':e['overall']})
save('comparison.json',{'newTrialsOnly':True,'rows':rows,'attachmentPassCount':0,'overallPassCount':0,'count':4,'noOldTrialsCombined':True,'syntheticTestsNotCounted':True})
# Preserve the exact execution scripts, not an inferred reconstruction.
for file in ['/tmp/prepare_relation_v2_run.py','/tmp/run_m_relation_v2_four.py','/tmp/finalize_relation_v2_four.py']:shutil.copyfile(file,O/Path(file).name)
report='''2026-11-25 JST M係り先診断 v2固定・4試行実行

AGENTS.md/git status、元設計、preflight-stop、評価器v2のREPORT/HANDOFF/リクエスト/Schema/期待値/計画を確認。旧証跡・正式判定・既存変更を保全。

実行前確認: v2評価器を凍結コピーし、ロード実体の絶対パス/sha256を固定。旧評価器は資料として保存されるだけで実行/importしていない。旧25人工テストのfixtureはv2に接続、追加42件もv2で通過。さらに本番のHTTP外側JSON→message.content未加工文字列→v2採点という同じresponse_pipelineで42件の人工入力を通し、外側JSONの重複キー拒否も確認。内容はjson.loadsして再生成せず直接v2へ渡す。矛盾/同値verbSpan・全階層キー重複は検出され、先/末尾/正解による上書きや救済はない。人工検査はモデル試行数に含めない。

保存整合: v2/元設計/preflight-stopのmanifest一致、期待値は元設計とbyte一致。2条件でSchema/user/settings一致、systemだけ手順差。正解語句/正解範囲はPRIVATE側で送信対象外。範囲の原文スライス一致。4件の既存未送信台帳・v2記録・送信マーカー/応答の不在を確認。予定内訳をplanned-execution.jsonに生成前保存。実行順はbaseline-1→procedure-1→baseline-2→procedure-2。前段0、係り先4、引用生成0、回帰0。全4回HTTP200/curl0、done=true/done_reason=stop。再試行0、指示/Schema/期待値変更0、追加モデルケース0。各応答を採点・保存してから次を実行した。

環境: Ollama実測前後とも0.40.18、v2保存時0.40.18と一致。qwen3.5:9b digest前後ともc97eb11d70b1acdc88af01eef566c1fe4f7fbe93eb1afc06871132f293ff425aで保存条件と一致。think=false/stream=false/temperature0/seed42/num_predict512。指定値は実送信JSONで確認、未指定のサーバー既定値を個別に測定済みとは主張しない。sandbox内メタデータ接続はcurl7、その後承認されたメタデータ取得がHTTP200。生成は承認された固定workerから各1回のみ。

版条件: v2計画の条件は版とdigest/settingsの再測定および差の記録。版の厳密一致は条件に記載されておらず、条件解除はしていない。モデル/設定一致は確認。過去0.40.17とはサーバー版差があるが、元25回実験そのものの版は未測定であり0.40.17と推定しない。今回環境内の比較と過去比較を区別する。

結果（範囲は0始まりUnicodeコードポイント半開区間）:
試行 | 実際の係り先範囲/全文引用 | 係り先一致 | ID/名詞位置/時間句位置 | 引用生成/必要修飾保持/前置き混入 | 総合
--- | --- | --- | --- | --- | ---
'''
for row in rows:report+=f"{row['trial']} | {row['actualVerbSpan']}「{row['actualQuote']}」 | 不合格 | 全て保持 | 全て評価対象外 | 不合格\n"
report+='''全件の期待係り先は「使った」[4,7)。baseline2件は「を片付けた」[10,15)、procedure2件は「を片付」[10,13)。原文上の返却範囲をそのまま表示し、格助詞除去・辞書形化・範囲修正・部分抽出をしていない。範囲は型/原文長の検査を満たすが、期待係り先を表しておらず意味不合格。ID/位置保持4/4で意味失敗を免除しない。係り先0/4・総合0/4。対象外/nullは成功換算しない。引用生成の成否はこの新応答から判定しない。

解釈: 同一版内で各条件2回が同じ出力を返したという今回の記録のみ。内部の係り先判断、旧引用生成の失敗原因、手順の効果、汎化、再現性を断定しない。旧引用抽出と今回ではタスク/Schema/指示が異なり、過去と合算しない。旧検証版の採用見送り・E/G/H回帰未実施・過去の正式判定は不変。今回4件の結果で旧結果を補完しない。

保存: trials/に各実送信JSON/送信前マーカー/HTTPヘッダー/未加工応答/stderr/transport/内容文字列/経路採点/段階別評価。runtime-pin/evaluator-pinに評価器版/sha256、environment.*に環境、actual-call-ledgerに実行回数/順序、comparisonに別採点。旧版呼出/修復/救済なし。準備時の/tmpと/private/tmpのパス比較を正規化した実行器確認は生成前に修正し、指示/Schema/期待値/評価器は変更しなかった。本体変更・commit/pushなし。
'''
save('REPORT.txt',report)
save('HANDOFF.txt','''評価器v2固定で予定4回を完了。順序baseline-1→procedure-1→baseline-2→procedure-2、再試行0。追加実行不要。
全4件係り先不一致/総合不合格。baselineは[10,15)「を片付けた」、procedureは[10,13)「を片付」。期待[4,7)「使った」。返却範囲を修正していない。
ID/名詞位置/時間句位置は全件保持。引用生成/必要修飾保持/前置き混入は対象外(null)で合格換算しない。
v2のみを本番パイプラインでロード。HTTP外側/未加工contentで重複キー拒否、42人工入力の経路確認済。旧評価器はimportせず、旧25fixtureもv2で検査。
Ollama0.40.18・digestは実行前後一致、保存v2版にも一致。v2計画に厳密版一致条件なし、差記録条件を遵守。過去0.40.17との環境差を今回の条件間差と混同しない。
今回0/4を過去と合算しない。原因/効果/再現性/内部過程を断定しない。旧検証版採用見送り、E/G/H回帰未実施、旧正式判定不変。
REPORT/comparison/trial-evaluations/actual-call-ledger/environment-comparison/runtime-pin/trialsを参照。生応答からの修復・救済なし。本体/commit/pushなし。
''')
b=json.loads((O/'preservation-before.json').read_text());git=lambda *a:subprocess.check_output(['git',*a],cwd=R)
assert b['head']==git('rev-parse','HEAD').decode().strip() and b['diffSha256']==hashlib.sha256(git('diff','--binary','HEAD')).hexdigest() and b['indexSha256']==h(R/'.git/index')
old=json.loads((O/'evidence-hashes.before.json').read_text());assert all(h(Path(k))==v for k,v in old.items())
save('preservation-result.json',{'allOldEvidenceFilesUnchanged':True,'headDiffIndexUnchanged':True,'modelCalls':4,'retries':0,'sourceChanges':0,'oldFormalJudgmentsUnchanged':True,'EGHRegression':'NOT_RUN','oldExperimentalAdoption':'REJECTED','commitPush':False})
save('manifest-sha256.json',{str(p.relative_to(O)):h(p) for p in O.rglob('*') if p.is_file() and p!=O/'manifest-sha256.json'})
print('Finalized 4 calls; all old evidence preserved; overall 0/4')

import pathlib,json,hashlib,subprocess,ast
p=pathlib.Path(__file__).resolve().parent;b=p.parent;source=b/'candidate-selection-routed-direct-unseen-twenty-2026-11-28'
assert not (p/'temporary-server.pid.json').exists() and not (p/'frozen-hashes.json').exists(),'Do not overwrite a prepared or started run'
original=json.loads((p/'frozen-input-hashes.json').read_text())
for f,h in original.items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h,f
assert (p/'requests.json').read_bytes()==(source/'requests.json').read_bytes()
assert (p/'fallback-requests.json').read_bytes()==(source/'fallback-requests.json').read_bytes()
deps={'nodeVersion':subprocess.check_output(['node','--version'],text=True).strip(),'validationModule':'dist/candidate-selection.js','validationModuleSha256':hashlib.sha256((p.parents[2]/'dist/candidate-selection.js').read_bytes()).hexdigest()}
(p/'execution-dependencies.json').write_text(json.dumps(deps,indent=2)+'\n')
s=(source/'run-temporary.py').read_text();start=s.index('gate=json.loads(');end=s.index("version=get(11434,'/api/version');",start)
gates="""full=O.with_name('candidate-selection-direct-adjacency-fallback-full-2026-11-28')
fresh=O.with_name('candidate-selection-routed-direct-unseen-twenty-2026-11-28')
assert json.loads((full/'completion-audit.json').read_text())['allFullRegressionRequirementsMet'],'Full regression audit not met'
assert json.loads((fresh/'summary.json').read_text())['eligibleForTiming'],'Unseen 20-case gate not met'
assert json.loads((fresh/'completion-audit.json').read_text())['allTwentyRequirementsMet'],'Unseen response audit not met'
assert hashlib.sha256(pathlib.Path(B).read_bytes()).hexdigest()==json.loads((full/'temporary-launch.json').read_text())['binarySha256'],'Ollama binary changed'
"""
s=s[:start]+gates+s[end:]
s=s.replace(' os.killpg(server.pid,signal.SIGTERM)\n',' try:os.killpg(server.pid,signal.SIGTERM)\n except ProcessLookupError:pass\n')
ast.parse(s);(p/'run-temporary.py').write_text(s)
script=(p/'benchmark.mjs').read_text()
needle="const primary=read('requests.json')"
insert="""const dependency=read('execution-dependencies.json');
if(process.version!==dependency.nodeVersion||createHash('sha256').update(readFileSync(new URL('../../../dist/candidate-selection.js',root))).digest('hex')!==dependency.validationModuleSha256)throw Error('Execution dependency changed');
save('execution-environment.json',{nodeVersion:process.version,validationModuleSha256:dependency.validationModuleSha256});
"""
assert needle in script;script=script.replace(needle,insert+needle);(p/'benchmark.mjs').write_text(script)
(p/'EXECUTION-DESIGN.txt').write_text('各ケースのwire本文を起動時に一度だけJSON.stringifyし、両方式・全セットで同じ文字列を送る。各送信本文とSHA256、送信/受信UTC・monotonic時刻、生応答を保存。全20件を各方式1回ウォームアップして集計外とし、A1/B1/B2/A2/A3/B3を直列実行。Bは2論理ケースのbarrier、各ケース内の位置不一致時役割分類は最大1回。無効・未完了応答は不合格、再送なし。通信未完了の場合は現在の組の完了/失敗後に以後の送信を中止し、未実行を成功に数えない。意味選択の不合格だけでは固定セットを差し替えず続行。時間は最初のfetch開始直前から全件の最終response.text受信完了まで。ウォームアップの合否も別記し、集計対象から除外した失敗を隠さない。実行ゲートは全回帰および未見20件の合格と監査、一時サーバー停止まで。本体・通常設定変更なし。\n')
files=list(original)+['benchmark.mjs','run-temporary.py','execution-dependencies.json','EXECUTION-DESIGN.txt']
(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in files},indent=2)+'\n')
print('Timing runner and dependencies frozen; execution gated on unseen 20/20 and audit; no HTTP')

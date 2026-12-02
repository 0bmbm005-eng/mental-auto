import pathlib,json,hashlib
O=pathlib.Path(__file__).resolve().parent
read=lambda p:json.loads(p.read_text())
s=read(O/'summary.json');lines=['4件一括：Iだけ末尾へ移動する比較','元の順序 I→L→M→V、比較順序 L→M→V→I（V=花瓶）。','送信前に、ケース順以外の全フィールド・ケース内部の一致を検証。元版は前回Bの保存済みバイト列を維持。','ウォームアップ各1回は集計から除外。計測各3回、先行順は元→I末尾、I末尾→元、元→I末尾。すべて直列。','時間はcurl起動直前から生応答受信直後までのperf_counter差。','モデル・生成設定・Schemaは前回Bと同じ。期待値は採点専用。','']
failures=[]
for m in ['original','i-last']:
 r=s[m];lines.append(f"{m}: {r['passCount']}/12合格、各回秒={r['setSeconds']}、中央値={r['medianSeconds']:.6f}秒")
for n in range(1,4):
 for m in ['original','i-last']:
  r=read(O/f'set-{n}'/m/'evaluation.json');lines.append(f'\nセット{n} {m}')
  for k,c in r['cases'].items():
   lines.append(f"{k}: 入力位置{c['requestPosition']}、引用={c['selectedQuote']}、範囲={c['spans']}、候補順位={c['candidateRank']}、合否={c['pass']}")
   if not c['pass']:failures.append({'set':n,'version':m,'caseId':k,**c})
  assert r['caseIdCheck']['exactlyFour'] and all(not r['caseIdCheck'][k] for k in ['missing','duplicates','unexpected','mismatchedMentions'])
checks=[read(f) for f in O.rglob('completion-check.json')];assert len(checks)==8 and all(c['notTruncated'] for c in checks)
assert all(read(O/'preservation.json').values())
lines+=['',s['conclusion'],'全測定でMは「そのあと使った」[0,7)を保持。ケースIDの欠落・重複・mentionId取り違えなし。','全8応答（ウォームアップ含む）は正常stop、入力1023トークンは実行context32768以内、出力は上限512未満。','ウォームアップ：元版4/4、I末尾版2/4（IとVが不合格）。測定合格数には含めない。','固定候補からの選択・今回の2通りの順序に限定した結果。プロンプトキャッシュはリセットしていない。','既存追跡差分・HEAD・前回証拠保持。本体変更、commit/pushなし。']
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');(O/'failures.json').write_text(json.dumps(failures,ensure_ascii=False,indent=2)+'\n');(O/'manifest-sha256.json').write_text(json.dumps({str(f.relative_to(O)):hashlib.sha256(f.read_bytes()).hexdigest() for f in O.rglob('*') if f.is_file() and f.name!='manifest-sha256.json'},indent=2)+'\n');print('\n'.join(lines[:10]));print('failures',len(failures))

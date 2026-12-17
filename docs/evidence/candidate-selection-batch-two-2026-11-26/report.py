from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
s=read(O/'summary.json');pres=read(O/'preservation.json');assert all(pres.values());checks=[read(p) for p in O.rglob('completion-check.json')];assert len(checks)==24 and all(c['notTruncated'] for c in checks)
failures=[];lines=['固定候補の単件A／2件一括B比較','順序：両方式ともL→M→V（花瓶）→I。A=4リクエスト、B=LM・VIの2リクエスト、すべて直列。','Aは選択基準1文追加済みの保存リクエストをバイト単位で保持。Bは前回4件一括からケース分割、計4件→計2件、Schema minItems/maxItems=2のみ変更。','モデル・生成設定は前回同一。期待値は採点専用。','両方式を各4件でウォームアップし集計から除外。測定順はA→B、B→A、A→B。','時間は最初のcurl起動直前から4件の生応答受信直後まで。呼び出し間の採点・証拠保存も含む。','']
for m in ['A','B']:
 r=s[m];lines.append(f"{m}: {r['passCount']}/12合格、セット秒={r['setSeconds']}、中央値={r['medianSeconds']:.6f}秒、レンジ={r['rangeSeconds']:.6f}秒")
for n in range(1,4):
 for m in ['A','B']:
  e=read(O/f'set-{n}'/m/'evaluation.json');lines.append(f'\nセット{n} {m}')
  for k,c in e['cases'].items():
   lines.append(f"{k}: 引用={c['selectedQuote']}、範囲={c['spans']}、候補順位={c['candidateRank']}、合否={c['pass']}")
   if not c['pass']:failures.append({'set':n,'method':m,'caseId':k,**c})
  for g,c in e['caseIdChecks'].items():assert not any(c[k] for k in ['missing','duplicates','unexpected','mismatchedMentions']) and c['exactlyTwo']
lines+=['',f"中央値短縮={s['medianSavingSeconds']:.6f}秒（{s['medianSavingPercent']:.2f}%）、方式内最大レンジ={s['maxWithinMethodRangeSeconds']:.6f}秒。",'今回の固定4ケースでは2件一括を採用候補とする。' if s['batchAdoptionCandidate'] else '今回の採用候補条件は未達。','前回の4件一括L→M→V→Iは6/12合格（過去の保存結果。今回再実行していない）。','全24生成（warmup含む）正常stop、入力は実行context長以内、出力512トークン未満。','BのID欠落・重複・mentionId取り違えなし。キャッシュリセットなし。','既存追跡差分・HEAD・元証拠保持。本体変更、commit/pushなし。']
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');(O/'failures.json').write_text(json.dumps(failures,ensure_ascii=False,indent=2)+'\n');(O/'manifest-sha256.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json'},indent=2)+'\n');print(s);print('failures',failures)

# coding: utf-8
import json,pathlib,hashlib
OUT=pathlib.Path(__file__).resolve().parent
ROOT=OUT.parents[2]; BASE=ROOT/'docs/evidence'
def load(p): return json.loads(p.read_text())
def sha(v): return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def save(n,v): (OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
fixtures={}; hashes={}; systems=set(); observations=0
for name in ['canonical-span-order-ab','canonical-unseen-eight']:
 p=BASE/('candidate-selection-'+name+'-2026-11-27')
 requests=load(p/'requests.json'); gold=load(p/'expected.PRIVATE.json')
 for r in load(p/'results.json'):
  key=r['variant']
  if not key.endswith('-canonical'): continue
  q=requests[key]; g=gold[key]; d=json.loads(next(m['content'] for m in q['messages'] if m['role']=='user'))
  systems.add(next(m['content'] for m in q['messages'] if m['role']=='system'))
  assert d['quote'][g['expectedSpan'][0]:g['expectedSpan'][1]]==g['expectedQuote']
  assert d['candidateQuotes'][g['expectedRank']-1]==g['expectedQuote']
  for m in d['nounMentions']: assert d['quote'][m['start']:m['end']]==m['coreQuote']
  for c in d['candidateQuotes']: assert d['quote'].count(c)==1
  rawfile=p/key/'response.raw.json'; raw=load(rawfile)
  assert raw.get('done') is True and raw.get('done_reason')=='stop'
  assert 0<raw['prompt_eval_count']<32768 and raw['eval_count']<512
  parsed=json.loads(raw['message']['content'])
  chosen=parsed['selectedQuote']; start=d['quote'].index(chosen); end=start+len(chosen)
  passed=(parsed['mentionId']==d['selectionTargetId'] and chosen==g['expectedQuote'] and [start,end]==g['expectedSpan'])
  assert passed==r['pass']
  h=sha(q); entry=fixtures.setdefault(h,{'suiteId':'C%03d'%(len(fixtures)+1),'caseId':r['caseId'],'requestHash':h,'request':q,'expectedQuote':g['expectedQuote'],'expectedSpan':g['expectedSpan'],'expectedRank':g['expectedRank'],'historicalObservations':[]})
  assert entry['expectedQuote']==g['expectedQuote'] and entry['expectedSpan']==g['expectedSpan']
  entry['historicalObservations'].append({'source':str(rawfile.relative_to(ROOT)),'pass':passed,'selectedQuote':chosen,'span':[start,end]})
  hashes[str(rawfile.relative_to(ROOT))]=hashlib.sha256(rawfile.read_bytes()).hexdigest(); observations+=1
assert len(systems)==1
entries=list(fixtures.values())
save('requests.json',{e['suiteId']:e['request'] for e in entries})
save('expected.PRIVATE.json',{e['suiteId']:{k:e[k] for k in ['caseId','expectedQuote','expectedSpan','expectedRank']} for e in entries})
save('suite-manifest.json',[{k:v for k,v in e.items() if k!='request'} for e in entries])
save('source-hashes.json',hashes)
failed=[e for e in entries if any(not o['pass'] for o in e['historicalObservations'])]
lines=['共通評価セット v1（保存結果の整理。新規推論なし）',f'重複を除いた固定リクエスト: {len(entries)}件。参照した実行: {observations}件。','同一リクエストはJSON正規化SHA256で統合。指定順・逆順が正規化後に同じリクエストになったものは重複加点しない。','保存済み基準方式: 対象名詞の範囲に重なる候補を除外、開始位置・終了位置順、API Schema enum制約、時間保持指示。','全リクエストの選択指示が同一であること、コードポイント範囲、候補順位、生応答の完了・非打切り、採点一致を確認。','異なる実験時点の保存結果であり、このセットを一度に再実行した成績や未知例での精度ではない。','今回参照した2実験にはK3が含まれない。K3には読みの曖昧さと不合格が別記録に残っており、除外による改善とは扱わない。','T2の入れ子修飾全体を含む期待値は既存採点基準を保持。結果を見て短縮しない。','今後の採用条件: 同じ全固定リクエストを対照・比較で実行し、既存成功例の退行ゼロかつ難例の改善。未実行を合格扱いしない。','候補の並べ替えや除外を比較する場合は別方式として記録し、同一本文比較とは呼ばない。','このセットは既知例。採用前には別の未見ケースでの検証が必要。','精度未達の変更は本体へ反映しない。','保存済みの不合格:']
for e in failed:
 lines.append(f"{e['suiteId']} / {e['caseId']}: 期待 {e['expectedQuote']} {e['expectedSpan']}; 実際 "+'; '.join(str((o['selectedQuote'],o['span'])) for o in e['historicalObservations'] if not o['pass']))
lines+=['本体・通常Ollama設定の変更なし。サーバー起動・新規推論・commit・pushなし。']
(OUT/'REPORT.txt').write_text('\n'.join(lines)+'\n')
print('\n'.join(lines))

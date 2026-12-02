import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');qs=load('requests.json');gold=load('expected.PRIVATE.json');diff=load('diff-check.json');cleanup=load('cleanup.json');assert len(r)==12 and cleanup['temporaryPortClosed'] and cleanup['usualVersionUnchanged']
for f,h in load('frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h
for x in diff:
 key=x['variant'];base=qs[key.split('-')[0]+'-OO'];q=copy.deepcopy(qs[key]);d=json.loads(q['messages'][1]['content']);original=json.loads(base['messages'][1]['content']);t=original['nounMentions'][0];noun=t['coreQuote'];expected=copy.deepcopy(original);chars=list(expected['quote'])
 for pos,word in zip(x['nounPositions'],[x['firstNoun'],x['targetNoun']]):chars[pos:pos+len(noun)]=list(word)
 expected['quote']=''.join(chars);expected['nounMentions'][0]['coreQuote']=x['targetNoun'];assert d==expected;q['messages'][1]=base['messages'][1];assert q==base
s={'requests':12,'pass':sum(x['pass'] for x in r),'groups':{},'adopted':False}
for same in [True,False]:
 variants={x['variant'] for x in diff if x['sameNoun']==same};rows=[x for x in r if x['variant'] in variants];s['groups']['sameNoun' if same else 'differentNouns']={'pass':sum(x['pass'] for x in rows),'total':len(rows)}
lines=['名詞の同一性2×2診断：3原文×4条件、各1回、計12回。JST 2026-11-28。',json.dumps(s,ensure_ascii=False),'第1名詞と対象名詞を同じ長さの別語へ置換。OO/OA/AO/AAで名詞自体の効果と重複の関連を探索。候補・順序・位置・時間表現・動詞・指示・Schema・モデル・設定を固定。A1/A3の指示は現行版へ統一したため、古い保存結果との単純比較はしない。期待値は採点のみ。']
for x in r:
 z=x.get('selection');g=gold[x['variant']];c=load(x['variant']+'/completion.json');score=bool(c['complete'] and x['ok'] and z and z['selectedQuote']==g['expectedQuote'] and [z['start'],z['end']]==g['expectedSpan']);assert x['pass']==score;m=next(y for y in diff if y['variant']==x['variant']);selection=f"{z['selectedQuote']} [{z['start']},{z['end']}) 候補{z['rank']}位" if z else '選択未成立: '+x.get('error','unknown');lines.append(f"{x['variant']} {m['firstNoun']}→{m['targetNoun']}: {selection} / {'合格' if score else '不合格'} / complete={c['complete']}")
lines+=['各条件1回、既知原文の語彙置換であり一般的な因果や未知精度を証明しない。原文変更は本体の解決策として採用しない。43件実生成へ拡大せず。','一時サーバー停止済み。通常設定・本体変更、再試行、補正、commit、pushなし。'];(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))

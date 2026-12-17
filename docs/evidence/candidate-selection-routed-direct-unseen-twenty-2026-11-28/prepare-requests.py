import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent
base=b/'candidate-selection-direct-adjacency-fallback-full-2026-11-28'
templates=b/'candidate-selection-prefilter-single-ten-ab-2026-11-28'
def load(d,f):return json.loads((d/f).read_text())
def save(f,x):(p/f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
assert not (p/'temporary-server.pid.json').exists()
original=load(p,'frozen-input-hashes.json')
for f,h in original.items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h
inputs=load(p,'inputs.json');gold=load(p,'expected.PRIVATE.json');directBase=next(iter(load(base,'requests.json').values()));roleBase=next(iter(load(base,'fallback-requests.json').values()));prompts=load(templates,'requests.json')
out={};fallback={};chains={};expected={}
for d0 in inputs:
 d=copy.deepcopy(d0);c=d['sourceId'];k=c+'-scope';target=next(m for m in d['nounMentions'] if m['mentionId']==d['selectionTargetId'])
 chain=sorted([s for s in d['candidateQuotes'] if d['quote'].index(s)+len(s)==target['start']],key=len,reverse=True);assert chain
 pairs=[]
 for i,(long,short) in enumerate(zip(chain,chain[1:])):
  assert long.endswith(short)
  pairs.append({'pairIndex':i+1,'longerQuote':long,'shorterQuote':short,'extraPrefix':long[:-len(short)]})
 d['prefixComparisons']=pairs;body=json.dumps(d,ensure_ascii=False,separators=(',',':'))
 q=copy.deepcopy(directBase);route='I-single' if any('、' in s for s in d['candidateQuotes']) else 'A1-single';q['messages'][0]=copy.deepcopy(prompts[route]['messages'][0]);q['messages'][1]['content']=body;q['format']=copy.deepcopy(prompts[route]['format']);q['format']['properties']['selectedQuote']['enum']=d['candidateQuotes'];out[k]=q
 r=copy.deepcopy(roleBase);r['messages'][1]['content']=body;a=r['format']['properties']['prefixRoles'];a['minItems']=a['maxItems']=len(pairs);a['items']['properties']['pairIndex']['enum']=list(range(1,len(pairs)+1)) or [1];prefix=r['messages'][0]['content'].split('出力JSON Schema:\n')[0];r['messages'][0]['content']=prefix+'出力JSON Schema:\n'+json.dumps(r['format'],ensure_ascii=False,indent=2)+'\n';fallback[k]=r
 assert q['messages'][1:]==r['messages'][1:] and q['options']==r['options'] and q['model']==r['model'] and q['think']==r['think']
 expected[k]=gold[c];chains[c]=chain
for f,x in [('requests.json',out),('fallback-requests.json',fallback),('expected-for-run.PRIVATE.json',expected),('chains.json',chains)]:save(f,x)
for f in ['prefix-role.mjs','expected-models.json']:(p/f).write_bytes((base/f).read_bytes())
s=(base/'benchmark.mjs').read_text().replace("gold=read('expected.PRIVATE.json')","gold=read('expected-for-run.PRIVATE.json')")
s=s.replace('if(!pass){save("early-stop.json",{executed:rows.length,planned:Object.keys(qs).length,failedKey:key});break;}','')
(p/'benchmark.mjs').write_text(s)
s=(base/'run-temporary.py').read_text();start=s.index('gate=json.loads(');end=s.index("version=get(11434,'/api/version');",start)
s=s[:start]+"gate=json.loads((O.with_name('candidate-selection-direct-adjacency-fallback-full-2026-11-28')/'summary.json').read_text());assert gate['eligibleForUnseen20'],'Full 66-condition gate not met'\n"+s[end:]
(p/'run-temporary.py').write_text(s)
(p/'EXECUTION-DESIGN.txt').write_text('固定20件に、全回帰と同じ14b思考ON直接選択＋位置不一致時のみ役割分類方式を機械適用。system本文/モデル/設定/選択ルールは維持し、Schemaの候補enumと比較件数だけ入力に対応。全回帰66/66前は起動不可。全20件を各1回、条件次第で追加役割分類1回、最大40HTTP。失敗しても残りを差し替えず全20件実行。再送なし、240秒制限、期待値は採点だけ。一時サーバー停止、本体/通常設定/commit/push変更なし。\n')
files=list(original)+['requests.json','fallback-requests.json','expected-for-run.PRIVATE.json','chains.json','prefix-role.mjs','expected-models.json','benchmark.mjs','EXECUTION-DESIGN.txt']
save('frozen-hashes.json',{f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in files})
print('20 requests prepared; original frozen inputs and expectations unchanged; no inference sent')

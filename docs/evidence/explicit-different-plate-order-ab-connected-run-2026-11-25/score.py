import json,pathlib,subprocess,hashlib,importlib.util
O=pathlib.Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
results={};lines=['2026-11-25 JST 皿の語順 A/B 接続診断','前回と同じモデルdigest・指示・Schema・生成設定。各段1回、再試行なし。','位置はUnicodeコードポイントの0始まり半開区間。期待値はこの採点処理のみで使用。','']
for case in ['A','B']:
 d=O/case;data=read(d/'frozen-design/stage1/public/input.json');r=read(d/'derivation-and-connection.json');cr=r.get('classificationRuntime') or {};cand=data['candidates']
 expected={x['id']:('物体' if x['surface']=='皿' else '時間' if x['surface'] in ['今日','昨日'] else '場所' if x['surface']=='台所' else 'その他') for x in cand}
 actual={x['id']:x['category'] for x in cr.get('classifications') or []}
 plates=[x for x in cand if x['surface']=='皿'];ids=[x['id'] for x in plates]
 classification=cr.get('status')=='ready' and actual==expected
 derivation=r.get('derivedIds')==ids and r.get('derivationAuditPass') is True
 connection=False;modifier=None;details=[];stop=None
 if (d/'stage2.sent.request.json').exists():
  sent=read(d/'stage2.sent.request.json');inp=json.loads(sent['messages'][1]['content'])
  connection=sent==r['request'] and inp==r['input'] and inp['nounMentions']==[{'mentionId':x['id'],'coreQuote':x['surface'],'start':x['start'],'end':x['end']} for x in plates]
  try:
   raw=read(d/'stage2.response.raw.json');content=raw['message']['content'];(d/'stage2.message.content.raw.txt').write_text(content)
   s=importlib.util.spec_from_file_location('runtime',d/'frozen-design/stage1/runtime.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
   obj=m.strict(content);errors=m.schema_errors(obj,sent['format']);maps=obj['mappings'];byid={x['mentionId']:x['modifierQuotes'] for x in maps}
   normal=raw.get('done') is True and raw.get('done_reason')=='stop' and read(d/'stage2.transport.json')=={'curlExitCode':0,'httpStatus':'200'}
   targets=['今日洗った','昨日の台所の'] if case=='A' else ['昨日の台所の','今日洗った']
   for plate,target in zip(plates,targets):
    quotes=byid.get(plate['id']);spans=[]
    for q in quotes or []:
     spans.append([[i,i+len(q)] for i in range(len(data['quote'])) if data['quote'].startswith(q,i)])
    match=bool(quotes) and ''.join(quotes)==target
    details.append({'id':plate['id'],'nounSpan':[plate['start'],plate['end']],'modifierQuotes':quotes,'quoteOccurrences':spans,'expected':target,'pass':match})
   modifier=normal and not errors and len(maps)==2 and set(byid)==set(ids) and all(x['pass'] for x in details)
  except Exception as e:modifier=False;stop=str(e)
 else:stop=read(d/'stop-reason.json')['reason']
 if (d/'stage1.response.raw.json').exists():
  try:(d/'stage1.message.content.raw.txt').write_text(read(d/'stage1.response.raw.json')['message']['content'])
  except Exception:pass
 result={'classificationPass':classification,'expectedClassification':expected,'actualClassification':actual,'objectIdDerivationPass':derivation,'connectionPass':connection,'modifierPass':modifier,'overallPass':all([classification,derivation,connection,modifier]),'distinctIdsAndPositionsMaintained':connection and len(set(ids))==2 and len({(x['start'],x['end']) for x in plates})==2,'occurrences':details,'stopReason':stop}
 results[case]=result;save(d/'evaluation.json',result)
 lines+=['【'+case+'】 '+data['quote'],'分類: '+str(classification),'物体ID導出: '+str(derivation),'接続一致: '+str(connection),'修飾対応: '+str(modifier),'全体: '+str(result['overallPass']),json.dumps(details,ensure_ascii=False),'停止理由: '+str(stop),'']
save(O/'summary.json',results)
after={'status':subprocess.check_output(['git','status','--short']).decode(),'diffHash':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'head':subprocess.check_output(['git','rev-parse','HEAD']).decode()};save(O/'preservation-after.json',after)
before=read(O/'preservation-before.json');preserved=before['diffHash']==after['diffHash'] and before['head']==after['head'];lines+=['本体・既存追跡変更の保全: '+str(preserved),'新規証跡のみ追加。本体変更・commit・pushなし。','各入力1試行の限定診断であり、再現性・汎化性能は未確認。','最終応答の名詞位置は送信inputとのID対応、修飾位置は引用の完全一致で確認。モデルによる数値位置生成ではない。']
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
save(O/'manifest-sha256.json',{str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json' and '__pycache__' not in str(p)})

# -*- coding: utf-8 -*-
import pathlib,json,importlib.util,hashlib
ROOT=pathlib.Path(__file__).resolve().parent
RUNTIME=ROOT.parent/'explicit-different-cup-il-four-trials-2026-11-25/I1/frozen-design/stage1/runtime.py'
s=importlib.util.spec_from_file_location('classifier_runtime',RUNTIME);validation=importlib.util.module_from_spec(s);s.loader.exec_module(validation)
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def evaluate(trial_dir,case):
 g=read(ROOT/'cases'/case/'expected.PRIVATE.json');result={'mode':g['mode'],'pass':False,'normalCompletion':False,'schemaPass':False,'idCoveragePass':False,'nounPositionsPass':False,'occurrences':[],'errors':[],'stop':None,'actual':None}
 try:
  req=read(trial_dir/'stage2.sent.request.json');inp=json.loads(req['messages'][1]['content']);mentions=inp['nounMentions'];ids=[x['mentionId'] for x in mentions];raw=validation.strict((trial_dir/'stage2.response.raw.json').read_text());content=raw['message']['content'];(trial_dir/'stage2.message.content.raw.txt').write_text(content);obj=validation.strict(content);result['actual']=obj;errors=validation.schema_errors(obj,req['format']);result['errors']=errors;result['schemaPass']=not errors
  normal=read(trial_dir/'stage2.transport.json')=={'curlExitCode':0,'httpStatus':'200'} and raw.get('done') is True and raw.get('done_reason')=='stop';result['normalCompletion']=normal
  if errors:return result
  maps=obj['mappings'];byid={x['mentionId']:x['modifierQuotes'] for x in maps};coverage=len(maps)==len(ids) and set(byid)==set(ids);result['idCoveragePass']=coverage
  positionpass=inp['quote']==g['quote'] and [[x['start'],x['end']] for x in mentions]==[e['nounSpan'] for e in g['occurrences']] and len(set(ids))==len(ids) and len({(x['start'],x['end']) for x in mentions})==len(mentions) and all(inp['quote'][x['start']:x['end']]==x['coreQuote'] for x in mentions);result['nounPositionsPass']=positionpass
  for x in mentions:
   expected=next((e for e in g['occurrences'] if e['nounSpan']==[x['start'],x['end']]),None);quotes=byid.get(x['mentionId']);matches=[{'quote':q,'occurrences':[[i,i+len(q)] for i in range(len(inp['quote'])) if inp['quote'].startswith(q,i)]} for q in quotes or []];ok=None
   if expected is not None and expected['modifierQuotes'] is not None:
    if not expected['modifierQuotes']:ok=quotes==[]
    else:
     cursor=expected['modifierSpans'][0][0];end=expected['modifierSpans'][-1][1];ok=isinstance(quotes,list) and bool(quotes)
     for q in quotes or []:
      if not q or inp['quote'][cursor:cursor+len(q)]!=q:ok=False
      cursor+=len(q)
     ok=ok and cursor==end and ''.join(quotes or [])==''.join(expected['modifierQuotes'])
   result['occurrences'].append({'id':x['mentionId'],'coreQuote':x['coreQuote'],'nounSpan':[x['start'],x['end']],'actualQuotes':quotes,'actualQuoteOccurrences':matches,'expected':expected,'pass':ok})
  structural=normal and coverage and positionpass and not errors;result['structuralPass']=structural;result['pass']=None if g['mode']=='observation-only' and structural else structural and all(x['pass'] is True for x in result['occurrences'])
  if not normal:result['stop']={'stage':'stage2','reason':'abnormal transport/completion'}
 except Exception as e:result['errors'].append(str(e));result['stop']={'stage':'stage2','reason':str(e)}
 return result

# -*- coding: utf-8 -*-
import pathlib,json,hashlib,subprocess,shutil,copy,difflib
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('explicit-different-cup-ilm-one-sentence-diagnostic-2026-11-25')
ADD='「本を戻した。そのあと、棚にあった箱を運んだ。」\n→ 箱の修飾引用は「棚にあった」。「そのあと」は主動作の「運んだ」にかかる。\n\n「本を戻した。そのあと開けた箱を運んだ。」\n→ 箱の修飾引用は「そのあと開けた」。「そのあと」は修飾節内の「開けた」にかかる。'
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
save(O/'preservation-before.json',{'status':subprocess.check_output(['git','status','--short']).decode(),'diffHash':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'head':subprocess.check_output(['git','rev-parse','HEAD']).decode()});shutil.copy('AGENTS.md',O/'AGENTS.reviewed.txt');save(O/'previous-evidence-hashes.json',{str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in P.rglob('*') if f.is_file()})
sources={'I1':'I1','I2':'I2','L':'L1','M':'M/revised'}
for t,source in sources.items():
 d=O/t;d.mkdir();old=json.loads((P/source/'stage2.sent.request.json').read_text());req=copy.deepcopy(old);s=old['messages'][0]['content'];req['messages'][0]['content']=s.replace('\n\nコードフェンス','\n\n'+ADD+'\n\nコードフェンス',1);check=copy.deepcopy(req);check['messages'][0]['content']=check['messages'][0]['content'].replace('\n\n'+ADD,'',1);assert check==old;save(d/'stage2.sent.request.json',req);save(d/'source-provenance.json',{'previousRequest':str(P/source/'stage2.sent.request.json'),'previousEvaluation':str(P/source/'evaluation.json'),'userContentByteIdentical':True,'onlyContrastExamplesAdded':True})
 goldsource=P/('M' if t=='M' else source)/'expected.PRIVATE.json';shutil.copy(goldsource,d/'expected.PRIVATE.json')
 if t=='I1':
  (O/'instructions.previous.txt').write_text(s);(O/'instructions.contrast.txt').write_text(req['messages'][0]['content']);(O/'instructions.diff.txt').write_text(''.join(difflib.unified_diff(s.splitlines(True),req['messages'][0]['content'].splitlines(True),fromfile='one-sentence-version',tofile='contrast-examples-version')))
save(O/'execution-plan.json',{'stage1Calls':0,'stage2Trials':list(sources),'retries':0,'sources':sources,'addedExamples':ADD});save(O/'frozen-expectation-hashes.json',{t:hashlib.sha256((O/t/'expected.PRIVATE.json').read_bytes()).hexdigest() for t in sources});print('Prepared 4 stage2 requests; expectations frozen; only examples added')

from pathlib import Path
import hashlib,json
from datetime import datetime
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/'install-manifest.json').read_text())
allowed={Path('/Users/kei/projects/KG/mental-auto/memory/2026年11月28日.md'),Path('/Users/kei/projects/KG/mental-auto/memory/mental-auto 開発の全体まとめ.md')}
assert len(manifest)==2 and {Path(m['target']) for m in manifest}==allowed
staged=[]
for m in manifest:
 t=Path(m['target']); data=(ROOT/m['prepared']).read_bytes(); original=t.read_bytes()
 assert hashlib.sha256(original).hexdigest()==m['beforeSha256'],'Target changed; refusing overwrite'
 assert hashlib.sha256(data).hexdigest()==m['afterSha256'],'Prepared contents changed'
 staged.append((m,t,original,data))
for m,t,original,data in staged:
 (ROOT/(m['prepared']+'.before')).write_bytes(original)
for m,t,original,data in staged:
 assert t.read_bytes()==original
 t.write_bytes(data)
 assert t.read_bytes()==data
result={'savedAtJST':datetime.now(ZoneInfo('Asia/Tokyo')).isoformat(),'verified':True,'targets':[{'path':str(t),'sha256':hashlib.sha256(t.read_bytes()).hexdigest()} for _,t,_,_ in staged],'modelCalls':0,'commitOrPush':False}
(ROOT/'save-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))

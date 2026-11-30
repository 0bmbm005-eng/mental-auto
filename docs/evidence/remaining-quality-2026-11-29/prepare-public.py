"""Freeze the next 12 source-order external projections before generation/model use."""
from pathlib import Path
import json,hashlib,datetime
ROOT=Path(__file__).resolve().parent
DATA=ROOT.parent/'ud-candidate-eval-2026-11-29'
rows=[];gold={}
for block in (DATA/'ja_gsd-ud-test.conllu').read_text().strip().split('\n\n'):
    lines=block.splitlines();meta=dict(line[2:].split(' = ',1) for line in lines if line.startswith('# ') and ' = ' in line)
    source=meta.get('text','');tokens=[];cursor=0;valid=True
    for line in lines:
        if line.startswith('#'):continue
        f=line.split('\t')
        if not f[0].isdigit():continue
        start=source.find(f[1],cursor)
        if start<0 or source[cursor:start].strip():valid=False;break
        end=start+len(f[1]);cursor=end
        tokens.append(dict(id=int(f[0]),upos=f[3],head=int(f[6]),rel=f[7],form=f[1],start=start,end=end))
    if not valid:continue
    byid={t['id']:t for t in tokens}
    for t in tokens:
        if t['rel']!='acl' or t['upos']!='VERB' or byid.get(t['head'],{}).get('upos')!='NOUN':continue
        ids={t['id']}
        while True:
            more={x['id'] for x in tokens if x['head'] in ids}-ids
            if not more:break
            ids|=more
        selected=[x for x in tokens if x['id'] in ids];target=byid[t['head']]
        start=min(x['start'] for x in selected);end=max(x['end'] for x in selected)
        if end!=target['start'] or sorted(ids)!=list(range(min(ids),max(ids)+1)):continue
        cid=meta['sent_id']+'-acl-'+str(t['id'])
        rows.append(dict(caseId=cid,source=source,target=dict(mentionId='token-'+str(target['id']),coreQuote=target['form'],start=target['start'],end=target['end'])))
        gold[cid]=dict(quote=source[start:end],start=start,end=end)
        break
    if len(rows)==72:break
assert len(rows)==72
rows=rows[60:72];gold={r['caseId']:gold[r['caseId']] for r in rows}
def save(name,value):
    with (ROOT/name).open('x') as f:f.write(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
save('public-inputs.json',rows);save('public-expected.PRIVATE.json',gold)
save('public-provenance.json',dict(source='https://github.com/UniversalDependencies/UD_Japanese-GSD/tree/c662dc96ed5ee5ac0fc8b5e44261557e431f50e6',license='CC BY-SA 4.0',attribution='UD Japanese GSD contributors',changes='Eligible contiguous VERB acl subtree projections 61–72 in source order, one per sentence. Codepoint-aligned JSON.',limitations=['Syntactic projection, not product-specific annotation','Unknown overlap with model pretraining']))
paths=[ROOT/n for n in ['public-inputs.json','public-expected.PRIVATE.json','public-provenance.json','prepare-public.py']]+list((ROOT.parents[2]/'src/candidate_generation').glob('*.py'))
save('public-freeze.json',dict(timeUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),sha256={str(p.relative_to(ROOT.parents[2])):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}))
print('Fixed next 12 external projections, no generation or model calls')

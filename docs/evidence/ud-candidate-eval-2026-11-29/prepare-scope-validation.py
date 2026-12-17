"""Project external UD acl subtrees to contiguous modifier spans; no model/generator output read."""
import hashlib,json,datetime
from pathlib import Path
DATA=Path(__file__).resolve().parent
ROOT=DATA/'scope-validation'
ROOT.mkdir(exist_ok=False)
assert not (ROOT/'freeze.json').exists()
def save(name,value):(ROOT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
rows=[];gold={};skipped=[]
for block in (DATA/'ja_gsd-ud-test.conllu').read_text().strip().split('\n\n'):
    lines=block.splitlines();meta=dict(line[2:].split(' = ',1) for line in lines if line.startswith('# ') and ' = ' in line)
    source=meta.get('text','');tokens=[];cursor=0;valid=True
    for line in lines:
        if line.startswith('#'):continue
        fields=line.split('\t')
        if not fields[0].isdigit():continue
        start=source.find(fields[1],cursor)
        if start<0 or source[cursor:start].strip():valid=False;break
        end=start+len(fields[1]);cursor=end
        tokens.append(dict(id=int(fields[0]),form=fields[1],upos=fields[3],head=int(fields[6]),relation=fields[7],start=start,end=end))
    if not valid:skipped.append(dict(sentence=meta.get('sent_id'),reason='alignment'));continue
    byid={t['id']:t for t in tokens}
    for root in tokens:
        if root['relation']!='acl' or root['upos']!='VERB' or byid.get(root['head'],{}).get('upos')!='NOUN':continue
        descendants={root['id']}
        while True:
            extra={t['id'] for t in tokens if t['head'] in descendants}-descendants
            if not extra:break
            descendants|=extra
        selected=[t for t in tokens if t['id'] in descendants];target=byid[root['head']]
        start=min(t['start'] for t in selected);end=max(t['end'] for t in selected)
        if end!=target['start'] or sorted(descendants)!=list(range(min(descendants),max(descendants)+1)):continue
        cid=meta['sent_id']+'-acl-'+str(root['id'])
        rows.append(dict(caseId=cid,source=source,target=dict(mentionId='token-'+str(target['id']),coreQuote=target['form'],start=target['start'],end=target['end'])))
        gold[cid]=dict(quote=source[start:end],start=start,end=end,subtreeTokenIds=sorted(descendants),sourceSentId=meta['sent_id'],rootTokenId=root['id'])
        break # First eligible acl in each sentence, source order; no result-based selection.
    if len(rows)==96:break
assert len(rows)==96
rows=rows[84:]
gold={row['caseId']:gold[row['caseId']] for row in rows}
save('inputs.json',rows);save('expected.PRIVATE.json',gold);save('excluded.json',skipped)
save('provenance.json',dict(repository='https://github.com/UniversalDependencies/UD_Japanese-GSD',commit='c662dc96ed5ee5ac0fc8b5e44261557e431f50e6',license='CC BY-SA 4.0',attribution='UD Japanese GSD contributors; source README and LICENSE retained',projection='Next 12 source-order sentences after the first 84 development cases with a contiguous VERB acl subtree ending immediately before a NOUN head; one target per sentence; no product-specific reannotation',limitations=['UD syntax is not a direct annotation of product semantics','Corpus/model pretraining overlap unknown; independent source annotations, not proven unseen training data']))
paths=[DATA/n for n in ['ja_gsd-ud-test.conllu','LICENSE.txt','README.md','prepare-scope-validation.py']]+[ROOT/n for n in ['inputs.json','expected.PRIVATE.json','provenance.json']]
paths+=list((DATA.parents[2]/'src/candidate_generation').glob('*.py'))
save('freeze.json',dict(timeUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={str(p.relative_to(DATA.parents[2])):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}))
print('Frozen 12 externally annotated subtree projections')

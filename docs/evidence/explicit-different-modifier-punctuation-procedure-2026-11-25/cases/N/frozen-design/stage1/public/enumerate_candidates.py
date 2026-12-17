"""Reproduce measured inventory. Writes JSON to stdout only; no model/network."""
import json,importlib.metadata
from pathlib import Path
from janome.tokenizer import Tokenizer

def enumerate_candidates(quote):
    rows=[];tokens=[];offset=0
    for i,t in enumerate(Tokenizer().tokenize(quote)):
        row={'tokenIndex':i,'surface':t.surface,'start':offset,'end':offset+len(t.surface),'partOfSpeech':t.part_of_speech,'baseForm':t.base_form,'reading':t.reading}
        if quote[row['start']:row['end']]!=row['surface']:raise ValueError('slice mismatch; stop, no search realignment')
        tokens.append(row);offset=row['end']
        if t.part_of_speech.split(',')[0]=='名詞':rows.append({'id':'c%03d'%(len(rows)+1),**{k:row[k] for k in ['tokenIndex','surface','start','end','partOfSpeech']}})
    if ''.join(r['surface'] for r in tokens)!=quote or offset!=len(quote):raise ValueError('source reconstruction mismatch')
    return tokens,rows

if __name__=='__main__':
    out=Path(__file__).resolve().parent
    if importlib.metadata.version('Janome')!='0.5.0':raise ValueError('Janome version mismatch')
    source=json.loads((out/'source.json').read_text());tokens,rows=enumerate_candidates(source['quote'])
    assert rows==json.loads((out/'expected-enumeration.PRIVATE.json').read_text())['candidates']
    assert tokens==json.loads((out/'janome-tokens.actual.json').read_text())
    print(json.dumps({'version':importlib.metadata.version('Janome'),'tokens':tokens,'candidates':rows},ensure_ascii=False,indent=2))

"""Offer a clause start after a nominal topic, retaining original scope candidates.

Developed using all 48 UD projection examples. This set is no longer held out.
The additional boundary is a proposal, not an assertion about topic attachment.
"""
import v9
VERSION = 'boundary-proposal-v10-nominal-topic-scope'

def generate(value):
    base = v9.generate(value)
    if not base['candidates']:
        return dict(base, version=VERSION)
    source, end = value['source'], value['target']['start']
    left = max([source.rfind(c, 0, end) for c in '。！？\n'] + [-1]) + 1
    tokens = base['tokens']
    starts = {c['start']: list(c['boundaryReasons']) for c in base['candidates']}
    for i, token in enumerate(tokens):
        if token['surface'] != 'は' or token['pos'][0] != '助詞' or i == 0:
            continue
        if tokens[i - 1]['pos'][0] != '名詞':
            continue
        if not any(t['pos'][0] == '動詞' for t in tokens[i + 1:]):
            continue
        position = left + token['end']
        while position < end and source[position] in ' 、,\t\r\n':
            position += 1
        if position >= end:
            continue
        if position in starts:
            starts[position].append('after_nominal_topic')
        elif len(starts) < 8:
            starts[position] = ['after_nominal_topic']
    candidates = [dict(candidateId=f'c{i:02d}', quote=source[start:end], start=start, end=end,
                       boundaryReasons=starts[start]) for i, start in enumerate(sorted(starts), 1)]
    return dict(base, version=VERSION, candidates=candidates)

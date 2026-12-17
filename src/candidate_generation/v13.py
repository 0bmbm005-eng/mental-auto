"""Retain v12 spans; propose topic boundaries after compound/relative frames.

Developed after the frozen public projections 73-84 (now development data).
No corpus identities or expected spans are read. Alternatives are not decisions.
"""
import v12

VERSION = 'boundary-proposal-v13-complex-topic'

def generate(value):
    base = v12.generate(value)
    if not base['candidates']:
        return dict(base, version=VERSION)
    source, end = value['source'], value['target']['start']
    left = max([source.rfind(c, 0, end) for c in '。！？\n'] + [-1]) + 1
    tokens = base['tokens']
    starts = {c['start']: list(c['boundaryReasons']) for c in base['candidates']}
    for i, token in enumerate(tokens):
        if token['pos'][:2] != ['助詞', '係助詞'] or i == 0:
            continue
        compound = token['surface'] == 'は' and source[left:left + token['start']].endswith('として')
        relative_topic = (token['surface'] == 'も' and tokens[i - 1]['pos'][0] == '名詞'
                          and i + 1 < len(tokens) and tokens[i + 1]['pos'][0] == '名詞'
                          and any(t['pos'][0] == '動詞' for t in tokens[:i]))
        if not (compound or relative_topic) or not any(t['pos'][0] == '動詞' for t in tokens[i + 1:]):
            continue
        position = left + token['end']
        if position >= end or not source[position:end].strip():
            continue
        if position in starts:
            starts[position].append('after_complex_topic_frame')
        elif len(starts) < 8:
            starts[position] = ['after_complex_topic_frame']
    candidates = [dict(candidateId=f'c{i:02d}', quote=source[start:end], start=start, end=end,
                       boundaryReasons=starts[start]) for i, start in enumerate(sorted(starts), 1)]
    return dict(base, version=VERSION, candidates=candidates)

"""Preserve v11 and add a boundary after genitive の before an adjective.

Developed after evaluating the next twelve public UD projections. Those twelve
are now development data; this rule does not read corpus IDs or expected spans.
"""
import v11

VERSION = 'boundary-proposal-v12-genitive-adjective'

def generate(value):
    base = v11.generate(value)
    if not base['candidates']:
        return dict(base, version=VERSION)
    source, end = value['source'], value['target']['start']
    left = max([source.rfind(c, 0, end) for c in '。！？\n'] + [-1]) + 1
    tokens = base['tokens']
    starts = {c['start']: list(c['boundaryReasons']) for c in base['candidates']}
    for i, token in enumerate(tokens[:-1]):
        if (token['surface'] == 'の' and token['pos'][:2] == ['助詞', '連体化']
                and tokens[i + 1]['pos'][0] == '形容詞'
                and any(t['pos'][0] == '動詞' for t in tokens[i + 1:])):
            position = left + token['end']
            if position < end and source[position:end].strip():
                if position in starts:
                    starts[position].append('after_genitive_before_adjective_clause')
                elif len(starts) < 8:
                    starts[position] = ['after_genitive_before_adjective_clause']
    candidates = [dict(candidateId=f'c{i:02d}', quote=source[start:end], start=start, end=end,
                       boundaryReasons=starts[start]) for i, start in enumerate(sorted(starts), 1)]
    return dict(base, version=VERSION, candidates=candidates)

"""Bounded additional starts for discourse connectives, topics and quoted clauses.

The first two UD projection sets are development data. New candidates never
displace existing candidates within the eight-candidate budget.
"""
import v7
VERSION = 'boundary-proposal-v8-connective-topic-opening-quote'

def generate(value):
    base = v7.generate(value)
    source, end = value['source'], value['target']['start']
    left = max([source.rfind(c, 0, end) for c in '。！？\n'] + [-1]) + 1
    tokens = base['tokens']
    starts = {c['start']: list(c['boundaryReasons']) for c in base['candidates']}
    def add(position, reason):
        if position >= end or not source[position:end].strip(' 、,\t\r\n'):
            return
        if position in starts:
            starts[position].append(reason)
        elif len(starts) < 8:
            starts[position] = [reason]
    for i, token in enumerate(tokens):
        if i == 0 and token['pos'][0] == '接続詞':
            position = left + token['end']
            while position < end and source[position] in ' 、,\t\r\n':
                position += 1
            add(position, 'after_initial_discourse_connective')
        if token['surface'] == 'は' and i > 0 and tokens[i - 1]['pos'][:2] == ['名詞', '代名詞']:
            add(left + token['end'], 'after_pronominal_topic')
        if token['pos'][:2] == ['記号', '括弧開']:
            add(left + token['start'], 'opening_quote_included')
            add(left + token['end'], 'after_opening_quote')
    candidates = [dict(candidateId=f'c{i:02d}', quote=source[start:end], start=start, end=end,
                       boundaryReasons=starts[start]) for i, start in enumerate(sorted(starts), 1)]
    return dict(base, version=VERSION, candidates=candidates, status='candidates' if candidates else 'abstain',
                budgetExceeded=len(candidates) > 8)

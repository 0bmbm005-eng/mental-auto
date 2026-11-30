"""Additive boundary proposals for adnominals and embedded pronominal subjects.

Developed after the first fixed UD projection set; it is no longer held out.
No expected values, sentence IDs or noun-specific exceptions are used here.
"""
import v6
VERSION = 'boundary-proposal-v7-adnominal-pronominal-subject-predicate-required'

def generate(value):
    base = v6.generate(value)
    source, end = value['source'], value['target']['start']
    left = max([source.rfind(c, 0, end) for c in '。！？\n'] + [-1]) + 1
    tokens = base['tokens']
    starts = {c['start']: list(c['boundaryReasons']) for c in base['candidates']}
    for i, token in enumerate(tokens):
        if token['pos'][0] == '連体詞':
            starts.setdefault(left + token['start'], []).append('adnominal_boundary')
        if token['pos'][:2] == ['名詞', '代名詞'] and i + 1 < len(tokens):
            following = tokens[i + 1]
            if (following['surface'] == 'が' and following['pos'][:2] == ['助詞', '格助詞']
                    and token['end'] == following['start']
                    and source[left + following['end']:end].strip(' 、,\t\r\n')):
                starts.setdefault(left + token['start'], []).append('pronominal_subject_boundary')
    candidates = [dict(candidateId=f'c{i:02d}', quote=source[start:end], start=start, end=end,
                       boundaryReasons=starts[start]) for i, start in enumerate(sorted(starts), 1)]
    return dict(base, version=VERSION, candidates=candidates, status='candidates' if candidates else 'abstain',
                reasonCode='budget_exceeded' if len(candidates) > 8 else base['reasonCode'],
                budgetExceeded=len(candidates) > 8)

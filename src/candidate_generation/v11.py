"""Bounded scope alternatives and conservative review of continuative predicates.

Developed on the 60 published UD projections. No corpus IDs or gold are read.
An abstention requests review; it does not assert that the UD annotation is wrong.
"""
import previous
import v10
VERSION = 'boundary-proposal-v11-scope-alternatives-review'

def generate(value):
    base = v10.generate(value)
    source, end = value['source'], value['target']['start']
    left = max([source.rfind(c, 0, end) for c in '。！？\n'] + [-1]) + 1
    tokens = base['tokens']
    morphology = list(previous.TOKENIZER.tokenize(source[left:end]))
    # A continuative predicate directly before an object noun may be a separate
    # action ("調査し原因を調べる"). Do not force a relative-clause selection.
    target_end = value['target']['end']
    right = min([p for c in '。！？\n' if (p := source.find(c, target_end)) >= 0] + [len(source)])
    suffix = list(previous.TOKENIZER.tokenize(source[target_end:right]))
    target_token = next((t for t in previous.analyze(source[left:right]) if t['start'] == end - left), None)
    if (morphology and morphology[-1].part_of_speech.startswith('動詞,')
            and morphology[-1].infl_form in ['連用形', '連用タ接続']
            and target_token and target_token['pos'][0] == '名詞'
            and target_token['pos'][1] not in ['接尾', '非自立']
            and suffix and suffix[0].surface == 'を'
            and any(t.part_of_speech.startswith('動詞,') for t in suffix[1:])):
        return dict(base, version=VERSION, status='abstain', candidates=[],
                    reasonCode='continuative_before_object_requires_review',
                    reviewRequired=True, budgetExceeded=False)
    if not base['candidates']:
        return dict(base, version=VERSION)
    starts = {c['start']: list(c['boundaryReasons']) for c in base['candidates']}
    proposals = []
    for i, token in enumerate(tokens):
        tail = tokens[i + 1:]
        has_predicate = any(t['pos'][0] in ['動詞', '形容詞'] for t in tail)
        if not has_predicate:
            continue
        if token['surface'] == 'で' and token['pos'][:2] == ['助詞', '格助詞']:
            if tail and tail[0]['pos'][0] == '名詞' and any(t['surface'] == 'を' and t['pos'][0] == '助詞' for t in tail):
                proposals.append((left + token['end'], 'after_locative_before_object_clause'))
        if (token['surface'] == 'と' and token['pos'][:2] == ['助詞', '格助詞']
                and i > 0 and tokens[i - 1]['pos'][:2] == ['記号', '括弧閉']):
            proposals.append((left + token['end'], 'after_closed_quotation_particle'))
        if token['pos'][0] == '副詞':
            proposals.append((left + token['end'], 'after_adverb_scope_alternative'))
    # Prefer nearer additional boundaries only when the remaining budget is tight.
    for position, reason in sorted(proposals, reverse=True):
        if position >= end or not source[position:end].strip():
            continue
        if position in starts:
            starts[position].append(reason)
        elif len(starts) < 8:
            starts[position] = [reason]
    candidates = [dict(candidateId=f'c{i:02d}', quote=source[start:end], start=start, end=end,
                       boundaryReasons=starts[start]) for i, start in enumerate(sorted(starts), 1)]
    return dict(base, version=VERSION, candidates=candidates)

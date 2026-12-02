"""Propose verbatim spans before a single layout newline adjacent to target.

The shadow is only for morphological boundary proposals. The model still gets
the original source and target; whitespace is never included in these quotes.
Paragraph breaks and sentence punctuation retain their existing boundaries.
"""
import re
import v13

VERSION = 'boundary-proposal-v14-target-line-gap'

def generate(value):
    base = v13.generate(value)
    source, target = value['source'], value['target']
    end = target['start']
    edge = len(source[:end].rstrip(' \t\r\n'))
    gap = source[edge:end]
    if not re.fullmatch(r'[ \t]*\r?\n[ \t]*', gap):
        return base
    # Only remove the adjacent layout separator for analysis, keeping earlier
    # newlines and all punctuation. No joining across sentences or paragraphs.
    delta = end - edge
    shadow = dict(value, source=source[:edge] + source[end:],
                  target=dict(target, start=edge, end=target['end'] - delta))
    proposed = v13.generate(shadow)
    candidates = [dict(c, quote=source[c['start']:c['end']],
                       boundaryReasons=c['boundaryReasons'] + ['before_single_target_line_gap'])
                  for c in proposed['candidates']]
    return dict(proposed, version=VERSION, candidates=candidates)

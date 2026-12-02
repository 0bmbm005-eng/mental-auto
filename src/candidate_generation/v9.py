"""Keep both readings of numeric calendar adjunct scope, without pruning originals."""
import re
import v8
VERSION = 'boundary-proposal-v9-numeric-calendar-scope'
CALENDAR = re.compile(r'\d{4}年(?:\d{1,2}月)?(?:\d{1,2}日)?(?:には|に|は|も)')

def generate(value):
    base = v8.generate(value)
    source, end = value['source'], value['target']['start']
    left = max([source.rfind(c, 0, end) for c in '。！？\n'] + [-1]) + 1
    starts = {c['start']: list(c['boundaryReasons']) for c in base['candidates']}
    for match in CALENDAR.finditer(source, left, end):
        position = match.end()
        if position >= end:
            continue
        if position in starts:
            starts[position].append('after_numeric_calendar_adjunct')
        elif len(starts) < 8:
            starts[position] = ['after_numeric_calendar_adjunct']
    candidates = [dict(candidateId=f'c{i:02d}', quote=source[start:end], start=start, end=end,
                       boundaryReasons=starts[start]) for i, start in enumerate(sorted(starts), 1)]
    return dict(base, version=VERSION, candidates=candidates, status='candidates' if candidates else 'abstain',
                budgetExceeded=len(candidates) > 8)

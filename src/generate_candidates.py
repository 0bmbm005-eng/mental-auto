"""Production bridge for versioned boundary proposals; input never contains gold."""
import json,sys
from pathlib import Path
from importlib.metadata import version
if version('Janome') != '0.5.0':
    raise RuntimeError('Candidate generation requires Janome 0.5.0')
sys.path.insert(0,str(Path(__file__).resolve().parent/'candidate_generation'))
import v14
values=json.load(sys.stdin)
if not isinstance(values,list) or len(values)>100:
    raise ValueError('Expected at most 100 candidate inputs')
print(json.dumps([v14.generate(value) for value in values],ensure_ascii=False))

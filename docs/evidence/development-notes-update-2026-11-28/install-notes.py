# coding: utf-8
import pathlib,json,hashlib
p=pathlib.Path(__file__).resolve().parent;t=pathlib.Path('/Users/kei/projects/KG/mental-auto/memory');guards=json.loads((p/'guards.json').read_text());names=['2026年11月27日.md','2026年11月28日.md','mental-auto 開発の全体まとめ.md']
for name in names:
 if name in guards:assert hashlib.sha256((t/name).read_bytes()).hexdigest()==guards[name],'Existing note changed'
 else:assert not (t/name).exists(),'New note already exists'
for name in names:
 if name in guards:(p/('before-'+name)).write_bytes((t/name).read_bytes())
for name in names:
 if name in guards:(t/name).write_bytes((p/name).read_bytes())
 else:
  with (t/name).open('xb') as f:f.write((p/name).read_bytes())
for name in names:assert (t/name).read_bytes()==(p/name).read_bytes()
print('3 development notes saved and verified')

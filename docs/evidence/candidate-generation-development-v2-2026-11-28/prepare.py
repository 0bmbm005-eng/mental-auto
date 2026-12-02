"""Fix engineering development cases before either implementation is run."""
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def save(name,value):
    (ROOT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n")
specs=[
    ("私は袋を運んだ。","袋",None,"known_failure_abstention"),
    ("食事を終えてさっき洗った皿をしまった。","皿","さっき洗った","known_failure_clause_boundary"),
    ("僕は箱を運んだ。","箱",None,"discourse_only"),
    ("昨日、私は鞄を運んだ。","鞄",None,"discourse_only"),
    ("彼女は封筒をしまった。","封筒",None,"discourse_only"),
    ("袋を運んだ。","袋",None,"empty_prefix"),
    ("作業を済ませて先ほど磨いた靴をしまった。","靴","先ほど磨いた","unlisted_time_after_conjunction"),
    ("手を洗ってたった今焼いたパンを食べた。","パン","たった今焼いた","unlisted_time_after_conjunction"),
    ("私が買った袋を運んだ。","袋","私が買った","protect_modifier_subject"),
    ("そのあと使った鍋を洗った。","鍋","そのあと使った","protect_internal_sequence"),
    ("先月買った箱に入っていた写真を整理した。","写真","先月買った箱に入っていた","protect_nested_modifier"),
    ("昨夜洗って今朝乾かした布をしまった。","布","昨夜洗って今朝乾かした","protect_serial_modifier"),
    ("赤くて、軽い箱を運んだ。","箱","赤くて、軽い","protect_parallel_property"),
    ("😀昨日洗った布をしまった。","布","昨日洗った","unicode_non_bmp"),
    ("か\u3099、昨日洗った布をしまった。","布","昨日洗った","unicode_combining"),
    ("食事を終えた後に先ほど洗った皿をしまった。","皿","先ほど洗った","remaining_other_clause_boundary"),
    ("君は袋を運んだ。","袋",None,"remaining_unregistered_subject"),
]
inputs=json.loads((ROOT/"known-inputs.json").read_text())
gold=json.loads((ROOT/"known-expected.PRIVATE.json").read_text())
for i,(source,noun,quote,kind) in enumerate(specs,1):
    case_id=f"PROBE{i:02d}"
    start=source.rindex(noun)
    inputs.append({"caseId":case_id,"source":source,"target":{"mentionId":case_id+"-target",
        "coreQuote":noun,"start":start,"end":start+len(noun)}})
    if quote is None:
        span=None
    else:
        assert source.count(quote)==1
        a=source.index(quote)
        span=[a,a+len(quote)]
        assert source[slice(*span)]==quote and span[1]<=start
    gold[case_id]={"expectedQuote":quote,"expectedSpan":span,"category":kind,
        "scope":"engineering development, not heldout"}
save("inputs.json",inputs)
save("expected.PRIVATE.json",gold)
files=["baseline.py","generate.py","prepare.py","known-inputs.json","known-expected.PRIVATE.json",
       "inputs.json","expected.PRIVATE.json","RULES.txt"]
save("pre-run-freeze.json",{"python":sys.version,"files":{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in files}})

"""Create candidate-free development inputs and separate scoring annotations."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT.parent
SOURCES = ["candidate-selection-direct-adjacency-fallback-full-2026-11-28",
           "candidate-selection-routed-direct-unseen-twenty-2026-11-28"]
inputs, gold, references, by_key, source_groups = [], {}, [], {}, {}
for folder in SOURCES:
    requests_path = EVIDENCE / folder / "requests.json"
    gold_path = EVIDENCE / folder / "expected.PRIVATE.json"
    requests = json.loads(requests_path.read_text())
    expected = json.loads(gold_path.read_text())
    for key, request in requests.items():
        users = [m for m in request["messages"] if m["role"] == "user"]
        assert len(users) == 1
        old = json.loads(users[0]["content"])
        target = next(m for m in old["nounMentions"] if m["mentionId"] == old["selectionTargetId"])
        source = old["quote"]
        gold_key = key if key in expected else old["sourceId"]
        g = expected[gold_key]
        a, b = g["expectedSpan"]
        assert source[a:b] == g["expectedQuote"]
        assert source[target["start"]:target["end"]] == target["coreQuote"]
        # Ignore historical IDs, candidate order and candidate vocabulary for dedup.
        identity = (source, target["start"], target["end"], target["coreQuote"])
        if identity in by_key:
            case_id = by_key[identity]
            assert gold[case_id]["expectedSpan"] == [a, b], "Conflicting annotations"
            assert gold[case_id]["expectedQuote"] == g["expectedQuote"]
        else:
            case_id = f"DEV{len(inputs)+1:03d}"
            by_key[identity] = case_id
            inputs.append({"caseId": case_id, "source": source,
                "target": {**target, "mentionId": case_id + "-target"}})
            gold[case_id] = {"expectedQuote": g["expectedQuote"], "expectedSpan": [a, b],
                "annotationStatus": "imported_saved_gold_not_new_semantic_review"}
            source_groups.setdefault(source, []).append(case_id)
        references.append({"caseId": case_id, "folder": folder, "requestKey": key, "goldKey": gold_key,
            "sourceId": old["sourceId"], "requestsSha256": hashlib.sha256(requests_path.read_bytes()).hexdigest(),
            "goldSha256": hashlib.sha256(gold_path.read_bytes()).hexdigest()})

def save(name, value):
    (ROOT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")

save("inputs.json", inputs)
save("expected.PRIVATE.json", gold)
save("provenance.json", references)
save("deduplication.json", {"references": len(references), "uniqueSourceTargets": len(inputs),
    "uniqueSources": len(source_groups), "duplicateReferences": len(references)-len(inputs),
    "sameSourceDifferentTargets": [v for v in source_groups.values() if len(v)>1],
    "templateIndependenceAudited": False,
    "policy": "Exact source plus target codepoint range/core; gold conflicts stop preparation"})

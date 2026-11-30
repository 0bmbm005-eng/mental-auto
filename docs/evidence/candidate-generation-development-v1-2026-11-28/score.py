"""Offline scoring: imports no generator and sends no model requests."""
import collections
import hashlib
import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def read(name):
    return json.loads((ROOT/name).read_text())
def save(name, value):
    (ROOT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n")

frozen = read("pre-run-freeze.json")
for name, digest in frozen["files"].items():
    assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest, name
inputs, gold, raw = read("inputs.json"), read("expected.PRIVATE.json"), read("raw-generated.json")
assert raw["inputSha256"] == frozen["files"]["inputs.json"]
assert raw["generatorSha256"] == frozen["files"]["generate.py"]
rows = raw["results"]
assert [r["caseId"] for r in rows] == [v["caseId"] for v in inputs]
results, templates = [], collections.defaultdict(list)
for value, generated in zip(inputs, rows):
    case_id, source, target = value["caseId"], value["source"], value["target"]
    expected = gold[case_id]
    a,b = expected["expectedSpan"]
    assert source[a:b] == expected["expectedQuote"]
    candidates = generated["candidates"]
    spans = [(c["start"],c["end"]) for c in candidates]
    valid = len(spans)==len(set(spans)) and spans==sorted(spans)
    for i,c in enumerate(candidates,1):
        valid &= (type(c["start"]) is int and type(c["end"]) is int and
            0<=c["start"]<c["end"]<=target["start"] and
            source[c["start"]:c["end"]]==c["quote"] and c["candidateId"]==f"c{i:02d}")
    matches = [i for i,c in enumerate(candidates,1) if
        [c["start"],c["end"]]==[a,b] and c["quote"]==expected["expectedQuote"]]
    covered = bool(matches)
    prefix = source[:target["start"]]
    # Descriptive surface tags, deliberately not semantic attachment annotations.
    tags=[]
    for tag, pattern in [
        ("time_surface",r"昨|今朝|今夜|先週|先月|翌|明日|明後日|来週|来月|来年|三日前"),
        ("duration_or_plan_surface",r"から|まで|予定"),
        ("connector_surface",r"そのあと|その後|それから|それまで"),
        ("contrast_surface",r"ではなく|でなく"),
        ("parallel_property_surface",r"くて、"),
        ("multiple_sentence_surface",r"。.+"),
        ("unicode_non_bmp",r"[^\u0000-\uffff]")]:
        if re.search(pattern,source): tags.append(tag)
    if source.count(target["coreQuote"])>1: tags.append("repeated_target_noun_surface")
    if "、" in prefix: tags.append("comma_before_target")
    repeated_candidates=[]
    for c in candidates:
        q=c["quote"]
        hits=[i for i in range(len(source)-len(q)+1) if source.startswith(q,i)]
        if len(hits)!=1: repeated_candidates.append({"candidateId":c["candidateId"],"positions":hits})
    longer=[c for c in candidates if c["start"]<a and c["end"]==b]
    shorter=[c for c in candidates if a<c["start"] and c["end"]==b]
    # Noun replacement only; no broad claim of syntactic-template independence.
    template=source.replace(target["coreQuote"],"<TARGET_NOUN>")
    templates[template].append(case_id)
    results.append({"caseId":case_id,"source":source,"target":target,
        "surfaceTags":tags,"expected":expected,"candidateCount":len(candidates),
        "exactCovered":covered,"goldRank":matches[0] if matches else None,
        "valid":bool(valid),"withinBudget":len(candidates)<=8,
        "pass":bool(covered and valid and len(candidates)<=8),
        "adapterUniqueQuotes":not repeated_candidates,
        "repeatedQuoteCandidates":repeated_candidates,
        "leftOverextendedCandidates":len(longer),"leftShortenedCandidates":len(shorter),
        "failure":None if covered else "expected_boundary_not_proposed",
        "candidates":candidates})
save("scoring.json",results)
save("structure-audit.json",{"classification":"surface features, not reviewed semantic scope",
    "counts":dict(collections.Counter(t for r in results for t in r["surfaceTags"])),
    "cases":[{"caseId":r["caseId"],"source":r["source"],"tags":r["surfaceTags"]} for r in results],
    "targetNounReplacementGroups":[{"template":k,"cases":v} for k,v in templates.items() if len(v)>1],
    "templateAuditLimit":"Only replacements of target coreQuote; other lexical/syntactic similarities not exhaustively audited"})
counts=[r["candidateCount"] for r in results]
summary={"scope":"known development only", "references":len(read("provenance.json")),
    "cases":len(results),"covered":sum(r["exactCovered"] for r in results),
    "valid":sum(r["valid"] for r in results),"withinBudget":sum(r["withinBudget"] for r in results),
    "pass":sum(r["pass"] for r in results),"failed":[r["caseId"] for r in results if not r["pass"]],
    "candidateCounts":{"median":statistics.median(counts),"max":max(counts),"total":sum(counts)},
    "coverageAtK":{str(k):sum(r["goldRank"] is not None and r["goldRank"]<=k for r in results) for k in [1,2,4,8]},
    "adapterUniqueQuoteCases":sum(r["adapterUniqueQuotes"] for r in results),
    "overextendedCandidateCount":sum(r["leftOverextendedCandidates"] for r in results),
    "shortenedCandidateCount":sum(r["leftShortenedCandidates"] for r in results),
    "modelRequests":0,"heldoutCasesRun":0,"selectionAccuracyMeasured":False,
    "candidateTimingSeconds":{"total":sum(r["elapsedSeconds"] for r in rows),"max":max(r["elapsedSeconds"] for r in rows)},
    "frozenArtifactsVerified":True}
save("summary.json",summary)
lines=["候補生成v1：既知集合の開発診断",json.dumps(summary,ensure_ascii=False),
    "正解/旧候補を渡さない別プロセスで生成後、保存済み期待値でコードポイント完全一致を採点。",
    "被覆は候補内に正解があること。引用選択の精度、意味的に不要な候補の除去、未見精度ではない。",
    "候補数・形式・予算は被覆と別集計。構造タグは表層特徴であり、時間の係り先の人手注釈ではない。",
    "対象名詞差替えだけで一致するテンプレートをstructure-audit.jsonへ保存。他の類似性は未監査。",
    "無修飾の棄権と未知語彙の境界に制約があるため、未見40件の評価・モデル接続には進んでいない。",
    "依存関係追加、Ollama送信、本体・通常設定変更、commit/pushなし。",
    "再現：python3 docs/evidence/candidate-generation-development-v1-2026-11-28/score.py"]
for r in results:
    lines.append(json.dumps({k:r[k] for k in ["caseId","source","exactCovered","goldRank","candidateCount","pass","failure"]},ensure_ascii=False))
(ROOT/"REPORT.txt").write_text("\n".join(lines)+"\n")
print(json.dumps(summary,ensure_ascii=False))

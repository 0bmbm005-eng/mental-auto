"""Boundary-proposal baseline. Reads source/target only; no scoring imports."""
import argparse
import hashlib
import json
import re
import time
from pathlib import Path

VERSION = "boundary-proposal-v1"
TIME = re.compile(r"一昨日|先々週|明後日|三日前|昨[日夜晩秋]|今[朝夜日]|翌[朝日週年]|明日|来[週月年]|先[週月]|そのあと|その後|それから|それまで|先に|前に")
CONNECTOR = re.compile(r"(?:そのあと|その後|それから)[、,]")


def generate(value):
    if set(value) != {"caseId", "source", "target"}:
        raise ValueError("Unexpected input keys")
    source, target = value["source"], value["target"]
    a, b = target["start"], target["end"]
    if not (type(a) is int and type(b) is int and 0 <= a < b <= len(source)):
        raise ValueError("Invalid target range")
    if source[a:b] != target["coreQuote"]:
        raise ValueError("Target quote mismatch")
    # Only current sentence; punctuation does not itself define semantic scope.
    left = max([source.rfind(c, 0, a) for c in "。！？\n"] + [-1]) + 1
    prefix = source[left:a]
    proposed = {}

    def add(pos, reason):
        if left <= pos < a:
            proposed.setdefault(pos, []).append(reason)

    add(left, "sentence_left_edge")
    for match in re.finditer(r"[、,]", prefix):
        add(left + match.end(), "after_comma")
    for match in TIME.finditer(prefix):
        add(left + match.start(), "temporal_or_sequence_expression")
    for match in CONNECTOR.finditer(prefix):
        add(left + match.end(), "after_standalone_connector_comma")
    match = re.match(r"[^\w\u3040-\u30ff\u3400-\u9fff]+", prefix)
    if match:
        add(left + match.end(), "after_symbol_prefix")
    match = re.match(r"(?:私は|僕は|自分は)[、,]?", prefix)
    if match:
        add(left + match.end(), "after_explicit_subject_prefix")
    candidates = [dict(candidateId=f"c{i:02d}", quote=source[s:a], start=s, end=a,
                       boundaryReasons=proposed[s])
                  for i, s in enumerate(sorted(proposed), 1)]
    return {"caseId": value["caseId"], "version": VERSION,
            "status": "candidates" if candidates else "abstain",
            "reasonCode": "budget_exceeded" if len(candidates) > 8 else
                          "boundary_proposals" if candidates else "no_left_context",
            "budgetExceeded": len(candidates) > 8, "candidates": candidates}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs")
    parser.add_argument("outputs")
    args = parser.parse_args()
    # Entire batch is produced before any scoring process is launched.
    raw = Path(args.inputs).read_bytes()
    rows = json.loads(raw)
    output = []
    for value in rows:
        t = time.perf_counter()
        result = generate(value)
        result["elapsedSeconds"] = time.perf_counter() - t
        output.append(result)
    Path(args.outputs).write_text(json.dumps({"inputSha256": hashlib.sha256(raw).hexdigest(),
        "generatorSha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "results": output}, ensure_ascii=False, indent=2) + "\n")

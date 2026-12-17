"""Postprocess optional daily targetQuote extraction with Janome."""
import json
import sys
import re
from datetime import date, timedelta
from itertools import combinations
from importlib.metadata import version


# Match only explicit equivalents of the full target, including its location.
TARGET_EQUIVALENTS = {"キッチンのシンク": "台所の流し"}


def normalize_action(action, tokenizer):
    action = action.strip()
    tokens = list(tokenizer.tokenize(action))
    verbs = [i for i, token in enumerate(tokens) if token.part_of_speech.startswith("動詞,")]
    if len(verbs) != 1 or "".join(token.surface for token in tokens) != action:
        return action
    index = verbs[0]
    prefix, verb, suffix = tokens[:index], tokens[index], tokens[index + 1:]
    if not all(token.part_of_speech.startswith("名詞,サ変接続,") for token in prefix):
        return action
    if not all(token.part_of_speech.startswith("助動詞,") and token.base_form == "た"
               for token in suffix):
        return action
    return "".join(token.surface for token in prefix) + verb.base_form


def correct_tail(target, action, tokenizer):
    tokens = list(tokenizer.tokenize(target))
    candidates = []
    if "".join(token.surface for token in tokens) == target:
        for i in range(1, len(tokens) - 1):
            particle, verb, *rest = tokens[i:]
            if (
                particle.surface == "を"
                and particle.part_of_speech.split(",")[:2] == ["助詞", "格助詞"]
                and verb.part_of_speech.startswith("動詞,")
                and verb.base_form == action
                and (all(token.part_of_speech.startswith("助動詞,") for token in rest)
                     or (len(rest) == 1 and rest[0].surface in ("て", "で")
                         and rest[0].part_of_speech.startswith("助詞,接続助詞,")))
            ):
                candidates.append("".join(token.surface for token in tokens[:i]))
    return candidates[0] if len(candidates) == 1 else target


def expand_left(target, content, tokenizer):
    positions = [i for i in range(len(content)) if content.startswith(target, i)]
    if not target or len(positions) != 1:
        return target
    end = positions[0]
    tokens = []
    cursor = 0
    for token in tokenizer.tokenize(content[:end]):
        start = content.find(token.surface, cursor, end)
        if start < 0 or not token.surface:
            return target
        cursor = start + len(token.surface)
        tokens.append((token, start, cursor))
    if not tokens or tokens[-1][2] != end:
        return target
    particle, start, _ = tokens[-1]
    if particle.surface != "の" or not particle.part_of_speech.startswith("助詞,連体化,"):
        return target
    cursor = start
    nouns = 0
    prefix_seen = False
    for token, left, right in reversed(tokens[:-1]):
        if right != cursor or any(char.isspace() for char in token.surface):
            break
        kind = token.part_of_speech.split(",")[0]
        if kind == "名詞" and not prefix_seen:
            nouns += 1
        elif kind == "接頭詞" and nouns:
            prefix_seen = True
        else:
            break
        start = left
        cursor = left
    return content[start:end] + target if nouns else target


def lacks_target_information(left, right):
    """Defer strict suffix pairs after existing deterministic matching."""
    short, long = sorted((left, right), key=len)
    return bool(short) and len(short) < len(long) and long.endswith(short)


def action_summary(target, action, tokenizer):
    # A compound action already has an object/recipient; do not invent its case.
    if any(token.part_of_speech.startswith("助詞,格助詞,")
           for token in tokenizer.tokenize(action)):
        return target + "：" + action
    return target + "を" + action


def repeated_patterns(days, tokenizer, include_candidates=False):
    groups = {}
    quotes = {}
    resolved_days = {}
    for day in sorted(days, key=lambda d: d["date"]):
        content = day["content"]
        resolved_today = []
        for pair in day["actions"]:
            target, action = pair["targetQuote"], pair["action"]
            if not target.strip() or not action.strip() or target == action or target not in content:
                continue
            action = normalize_action(action, tokenizer)
            target = correct_tail(target, action, tokenizer)
            if not target.strip() or target == action:
                continue
            target = expand_left(target, content, tokenizer).strip()
            reference = re.fullmatch(r"昨日と同じ(.+)", target)
            if reference:
                previous = str(date.fromisoformat(day["date"]) - timedelta(days=1))
                matches = {t for t, a in resolved_days.get(previous, [])
                           if a == action and t.endswith(reference.group(1))}
                if len(matches) != 1:
                    continue  # An unresolved reference must not become a literal target match.
                target = matches.pop()
            elif "同じ" in target or target.startswith(("その", "あの")):
                continue
            resolved_today.append((target, action))
            key = (TARGET_EQUIVALENTS.get(target, target), action.strip())
            groups.setdefault(key, set()).add(day["date"])
            quotes.setdefault(key, target)
        resolved_days[day["date"]] = resolved_today

    retained = {key: set(dates) for key, dates in groups.items() if len(dates) >= 2}
    for (target, action), dates in groups.items():
        other = groups.get((target + "の上", action), set())
        if any(left != right for left in dates for right in other):
            retained.setdefault((target, action), set()).update(dates | other)
    patterns = [
        {"summary": action_summary(target, action, tokenizer), "evidenceDates": sorted(dates)}
        for (target, action), dates in sorted(retained.items())
    ]

    if not include_candidates:
        return patterns

    candidates = []
    for left, right in combinations(groups, 2):
        _, action = left
        _, right_action = right
        if action != right_action:
            continue
        if left[0] + "の上" == right[0] or right[0] + "の上" == left[0]:
            continue
        dates = groups[left] | groups[right]
        if len(dates) < 2:
            continue
        # Exact targets and registered equivalents already share a group; the
        # existing "の上" match above also takes precedence over this guard.
        if lacks_target_information(quotes[left], quotes[right]):
            continue
        candidates.append({
            "targets": [quotes[left], quotes[right]],
            "summary": action_summary(left[0], action, tokenizer),
            "otherSummary": action_summary(right[0], action, tokenizer),
            "evidenceDates": sorted(dates),
        })
    return {"patterns": patterns, "candidates": candidates}


def main():
    try:
        if version("Janome") != "0.5.0":
            raise ImportError()
        from janome.tokenizer import Tokenizer
    except ImportError:
        sys.exit("Experimental repeatedPatterns requires Janome 0.5.0 for python3 (python3 -m pip install Janome==0.5.0)")
    if sys.argv[1:] != ["--check"]:
        result = repeated_patterns(
            json.load(sys.stdin), Tokenizer(), sys.argv[1:] == ["--semantic-candidates"]
        )
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()

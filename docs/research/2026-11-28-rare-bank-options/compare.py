"""Enumerate paired menu substitutions and their lexical reference shares, offline."""
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[3]
BANK = ROOT / "release/v0.1.1/web/banks.json"
SIX_COUNTS = ROOT / "docs/research/2026-11-28-missing-letters/six-frequencies.json"
SLICES = {"first": slice(0, 4), "last": slice(4, 8), "odd": slice(0, None, 2), "even": slice(1, None, 2)}


def slot_groups(words, rule):
    groups = defaultdict(list)
    for slot, word in enumerate(words, 1):
        groups[word[SLICES[rule]]].append(slot)
    return groups


def arm(words, counts, slot, fragment, groups):
    slots = groups[fragment]
    survivors = [words[i - 1] for i in slots]
    return {"clue": fragment, "slots": slots, "survivors": survivors,
            "target_share_of_subtitle_counts": counts[words[slot - 1]] / sum(counts[w] for w in survivors)}


def compare(left, right, cutoff):
    a, b = left["words"], right["words"]
    assert len(a) == len(b) == 64 and len(set(a)) == len(set(b)) == 64
    slots = list(range(1, len(a) + 1))
    changed = [i for i in slots if a[i - 1] != b[i - 1]]
    assert len(changed) == 12 and len(set(a) & set(b)) == 52
    rows = [{r["word"]: r for r in bank["lexical_rows"]} for bank in (left, right)]
    counts = [{w: r["subtitle_count"] for w, r in lookup.items()} for lookup in rows]
    replacements = []
    for i in slots:
        x, y = rows[0][a[i - 1]], rows[1][b[i - 1]]
        assert x["slot"] == y["slot"] == i
        assert x["subtitle_rank"] <= cutoff and (y["subtitle_rank"] > cutoff) == (i in changed)
        if i in changed:
            replacements.append({"slot": i, "default": [x["word"], x["subtitle_count"], x["subtitle_rank"]],
                                 "rare": [y["word"], y["subtitle_count"], y["subtitle_rank"]]})
    summary, cases, moved = {}, {}, {}
    for rule, mask in SLICES.items():
        groups_a, groups_b = (slot_groups(words, rule) for words in (a, b))
        changes = Counter()
        for i in slots:
            x, y = a[i - 1], b[i - 1]
            left_arm = arm(a, counts[0], i, x[mask], groups_a)
            right_arm = arm(b, counts[1], i, y[mask], groups_b)
            assert left_arm["slots"] == right_arm["slots"]
            different = left_arm["survivors"] != right_arm["survivors"]
            changes["changed_clues"] += left_arm["clue"] != right_arm["clue"]
            changes["changed_survivors"] += different
            changes["changed_survivors_at_shared_targets"] += x == y and different
            cases.setdefault(i, {"targets": [x, y], "arms": {}})["arms"][rule] = [left_arm, right_arm]
        summary[rule] = dict(changes)
        moved[rule] = {c: [groups_a[c], groups_b[c]] for c in sorted(groups_a.keys() & groups_b.keys())
                       if groups_a[c] != groups_b[c]}
    # Test cross-mask equality by slot, including paths a displayed rule excludes.
    for r, s in product(SLICES, repeat=2):
        def paths(words):
            other = slot_groups(words, s)
            return [(i, j) for i, w in enumerate(words, 1) for j in other.get(w[SLICES[r]], [])]
        assert paths(a) == paths(b)
    return {"replacements": replacements, "median_counts_in_changed_slots":
            [median(item[variant][1] for item in replacements) for variant in ("default", "rare")],
            "by_rule": summary, "same_clue_different_slots": moved, "cases_by_slot": cases}


if __name__ == "__main__":
    source = json.loads(BANK.read_bytes())
    banks = {bank["id"]: bank for bank in source["banks"]}
    cutoff = source["subtitle_source"]["default_cutoff_rank"]
    result = {family: compare(banks[family + "_default"], banks[family + "_rare"], cutoff)
              for family in ("halves", "parity")}
    six = json.loads(SIX_COUNTS.read_bytes())["words"]
    result["six32_words_beyond_cutoff"] = [w for w in banks["six32"]["words"] if six[w]["rank"] > cutoff]
    print(json.dumps(result, indent=2))

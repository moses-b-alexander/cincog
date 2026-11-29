"""Rebuild the proposed C4 panel from local records. No model or tracker dependencies."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
import json
from math import log2
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BANK = ROOT / "release/v0.1.1/web/banks.json"
ROSTER = ROOT / "reports/2026-11-28-local-decision-allowlist.json"
MASKS = {
    "delete_first": (3, 4, 5, 6), "delete_middle": (1, 2, 5, 6), "delete_last": (1, 2, 3, 4),
    "whole": tuple(range(1, 9)), "first": (1, 2, 3, 4), "last": (5, 6, 7, 8),
    "odd": (1, 3, 5, 7), "even": (2, 4, 6, 8),
}
SIX = [
    ("repeal", "delete_middle"), ("realty", "delete_last"), ("staled", "delete_first"),
    ("surest", "delete_last"), ("relist", "delete_last"), ("dialed", "delete_middle"),
    ("sadist", "delete_first"), ("distal", "delete_first"),
]
MATCHED = ("distress", "prompted", "brushing")
EIGHT_RULES = ("first", "last", "odd", "even")


def clue(word, rule):
    return "".join(word[pos - 1] for pos in MASKS[rule])


def survivors(words, rule, fragment):
    return [word for word in words if clue(word, rule) == fragment]


def graph_audit(bank):
    words, rules = bank["words"], bank["rules"]
    if len(set(words)) != len(words):
        raise ValueError("Duplicate menu word")
    for word in words:
        for rule, fragment in bank["clues"][word].items():
            assert clue(word, rule) == fragment
    edges = {}
    for a, b in combinations(words, 2):
        shared = {clue(a, r) for r in rules} & {clue(b, r) for r in rules}
        if shared:
            edges[a, b] = (sorted(r for r in rules if clue(a, r) == clue(b, r)), sorted(shared))
    assert edges == {(e["a"], e["b"]): (sorted(e["same"]), sorted(e["clues"])) for e in bank["edges"]}
    detail = {}
    for rule in rules if bank["id"] == "six32" else EIGHT_RULES:
        sizes = Counter(clue(w, rule) for w in words)
        detail[rule] = {
            "distinct_clues": len(sizes), "targets_with_multiple_survivors": sum(k for k in sizes.values() if k > 1),
            "maximum_size": max(sizes.values()), "within_rule_edges": sum(k * (k - 1) // 2 for k in sizes.values()),
        }
        if rule in rules:
            assert detail[rule]["within_rule_edges"] == bank["metrics"][rule]["edges"]
    return {"menu_size": len(words), "published_linked_pairs": len(edges), "masks": detail}


def lexical_reference(words, target, compatible, frequencies):
    counts = [frequencies[w] for w in compatible]
    return {"target_slot_one_based": words.index(target) + 1,
            "subtitle_counts_in_survivor_order": counts,
            "target_share_of_survivor_counts": frequencies[target] / sum(counts)}


def six_cell(words, word, rule):
    fragment = clue(word, rule)
    known = survivors(words, rule, fragment)
    paths = {candidate: [r for r in MASKS if r.startswith("delete_") and clue(candidate, r) == fragment]
             for candidate in words}
    hidden = {w: rs for w, rs in paths.items() if rs}
    return {"target": word, "rule": rule, "letters_retained": MASKS[rule], "clue": fragment,
            "shown_survivors": known, "hidden_word_and_rule_paths": hidden,
            "support_reduction_bits": log2(len(hidden) / len(known))}


def condition(words, word, rule, frequencies):
    fragment = clue(word, rule)
    known = survivors(words, rule, fragment)
    other_rule = {"odd": "even", "even": "odd", "first": "last", "last": "first"}.get(rule)
    return {"rule": rule, "letters_retained": MASKS[rule], "clue": fragment,
            "survivors": known, "lexical_reference": lexical_reference(words, word, known, frequencies),
            "other_mask_only": [w for w in words if other_rule and clue(w, other_rule) == fragment and w not in known]}


def lexical_diagnostics(bank):
    """Find other targets that can support each proposed eight-letter comparison."""
    words = bank["words"]
    frequency = {row["word"]: row["subtitle_count"] for row in bank["lexical_rows"]}
    matches = {key: [] for key in ("paired_equal_nontrivial_sets", "prefix_four_suffix_unique_rival_reversal",
                                    "four_way_overlap_and_close_odd_rival", "odd_ambiguous_even_unique")}
    for w in words:
        first, last, odd, even = [set(survivors(words, r, clue(w, r))) for r in EIGHT_RULES]
        if first == odd and last == even and first != last and min(len(first), len(last)) > 1:
            matches["paired_equal_nontrivial_sets"].append(w)
        if len(odd) == len(even) == 2 and odd != even and len(first) >= 4 and len(last) == 1:
            rivals = [next(iter(group - {w})) for group in (odd, even)]
            counts = [frequency[x] for x in rivals]
            if all(count is not None for count in [frequency[w], *counts]) and min(counts) < frequency[w] < max(counts):
                matches["prefix_four_suffix_unique_rival_reversal"].append(w)
        if len(odd) == 2 and len(last) == len(even) == 4 and 1 < len(last & even) < 4:
            counts = [frequency[x] for x in odd]
            if all(counts) and min(counts) / max(counts) >= 0.9:
                matches["four_way_overlap_and_close_odd_rival"].append(w)
        if len(odd) > 1 and len(even) == 1:
            matches["odd_ambiguous_even_unique"].append(w)
    return matches


def design():
    banks = {b["id"]: b for b in json.loads(BANK.read_bytes())["banks"]}
    roster = json.loads(ROSTER.read_bytes())
    assert len(set(c["manifest_sha256"] for c in roster["checkpoints"])) == len(roster["checkpoints"]) == 47
    six, common = banks["six32"], banks["parity_default"]
    all_six = [six_cell(six["words"], w, r) for w in six["words"] for r in six["rules"]]
    six_counts = {w: row["count"] for w, row in json.loads((HERE / "six-frequencies.json").read_bytes())["words"].items()}
    six_cases = [six_cell(six["words"], w, r) for w, r in SIX]
    for row in six_cases:
        row["lexical_reference_shown"] = lexical_reference(six["words"], row["target"], row["shown_survivors"], six_counts)
    # Each hidden word has one generating rule for its clue in this specific menu.
    assert all(len(rs) == 1 for row in all_six for rs in row["hidden_word_and_rule_paths"].values())
    eight = {}
    eight_counts = {row["word"]: row["subtitle_count"] for row in common["lexical_rows"]}
    for family, targets, rules in (("halves", MATCHED, ("whole", "first", "last")),
                                   ("alternating", MATCHED + ("earnings",), ("whole", "odd", "even"))):
        eight[family] = [{"target": w, "conditions": [condition(common["words"], w, r, eight_counts) for r in rules]} for w in targets]
    groups = defaultdict(int)
    for row in all_six:
        groups[f'{len(row["hidden_word_and_rule_paths"])} to {len(row["shown_survivors"])}'] += 1
    # Count visible design views; actual wire identity also requires identical serialized settings and prompts.
    views = []
    for row in six_cases:
        views.extend(("six32", row["clue"], visible_rule) for visible_rule in ("hidden", row["rule"]))
    for cases in eight.values():
        views.extend(("parity_default", arm["clue"], arm["rule"]) for case in cases for arm in case["conditions"])
    audit = {key: graph_audit(bank) for key, bank in banks.items()}
    n = len(roster["checkpoints"])
    return {
        "status": "proposed; no dispatch", "protocol": "p01", "checkpoints": n,
        "inputs_sha256_lf": {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                             for p in (BANK, ROSTER, HERE / "six-frequencies.json")},
        "menus_in_display_order": {b["id"]: b["words"] for b in (six, common)},
        "six32_shown_and_hidden_pairs": six_cases, "always_shown_on_parity_default": eight,
        "all_bank_audit": audit, "six32_all_target_rule_counts_by_hidden_to_shown_size": dict(sorted(groups.items())),
        "eight_letter_candidate_diagnostics": {key: lexical_diagnostics(b) for key, b in banks.items() if key != "six32"},
        "family_defaults_overlap": [w for w in banks["halves_default"]["words"] if w in common["words"]],
        "per_checkpoint": {"setups": len(six_cases) + sum(map(len, eight.values())),
                           "scored_conditions": len(views), "distinct_design_views": len(set(views))},
        "full_roster": {"scored_conditions": n * len(views), "distinct_checkpoint_views": n * len(set(views))},
    }


def verify_corpus(path):
    raw = path.read_bytes()
    excerpt = json.loads((HERE / "six-frequencies.json").read_bytes())
    assert sha256(raw).hexdigest() == excerpt["full_file_sha256"]
    wanted = excerpt["words"]
    recovered = {}
    for rank, line in enumerate(raw.splitlines(), 1):
        token, count = line.rsplit(None, 1)
        word = token.decode("utf8")
        if word in wanted:
            recovered[word] = {"count": int(count), "rank": rank}
    assert recovered == wanted


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare the enumeration with the committed panel")
    parser.add_argument("--corpus", type=Path, help="Also verify the 32 extracted subtitle counts against en_full.txt")
    args = parser.parse_args()
    if args.corpus:
        verify_corpus(args.corpus)
    result = design()
    if args.check:
        assert json.loads((HERE / "panel.json").read_bytes()) == json.loads(json.dumps(result)), "Panel differs"
        print("All six published graphs reproduced.", result["full_roster"])
    else:
        print(json.dumps(result, indent=2))

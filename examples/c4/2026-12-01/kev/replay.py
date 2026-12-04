"""Replay the December 1 Kev BASEBALL pilot. Run with Python 3 after extracting the site ZIP."""
from hashlib import sha256
import json
from math import fsum, isclose
from pathlib import Path
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def replay(root):
    checksums = read(root / "site-checksums.json")
    for name, expected in checksums.items():
        path = (root / name).resolve()
        require(path.is_relative_to(root.resolve()) and sha256(path.read_bytes()).hexdigest() == expected,
                f"Checksum mismatch for {name}")
    manifest = read(root / "manifest.json")
    verification = read(root / "verification.json")
    model, target, words = manifest["model"], manifest["target"], manifest["ordered_bank"]
    require(verification["new_run_id"] == "icvxnwvl" and model == verification["served_alias"]
            and manifest["selection"] == "argmax" and target == "baseball" and len(set(words)) == len(words) == 64,
            "Unexpected pilot identity or design")
    rows = []
    for arm, label, start, stop in (("whole", "Whole word", 0, 8), ("first", "First four", 0, 4), ("last", "Last four", 4, 8)):
        clue = target[start:stop]
        rule = f"{label} (letters retained: {start + 1} through {stop})"
        request = read(root / f"{arm}.request.json")
        require(request["model"] == model and list(request["questions"]["decision"]["criteria"]) == words
                and request["state"]["observation"] == {"fragment": clue, "delivery_rule": rule}, f"{arm} input differs")
        http = read(root / f"{arm}.receipt.json")["http"]
        require(http["status"] == 200, f"{arm} request failed")
        response = json.loads(http["response"])
        answer = response["answers"]["decision"]
        probs, guess = answer["probabilities"], answer["choice"]
        require(response["model"] == model and answer["type"] == "choice" and set(probs) == set(words)
                and all(type(p) in (int, float) and 0 <= p <= 1 for p in probs.values())
                and isclose(fsum(probs.values()), 1, rel_tol=0, abs_tol=1e-6)
                and probs[guess] == max(probs.values()), f"{arm} has an invalid decision")
        compatible = {w: probs[w] for w in words if w[start:stop] == clue}
        rows.append(dict(condition=arm, letters_retained=rule, clue=clue, guess=guess, correct=guess == target,
                         target_probability=probs[target], compatible_mass=fsum(compatible.values()), compatible_words=compatible))
    metrics = dict(trials=1, scheduled=3, admitted=3, correct=sum(r["correct"] for r in rows),
                   mean_target_probability=fsum(r["target_probability"] for r in rows) / len(rows))
    require({"metrics": metrics, "decisions": rows} == read(root / "outcomes.json") and metrics == verification["metrics"],
            "Replayed scores differ from the recorded pilot")
    return dict(run_id=verification["new_run_id"], options_per_decision=len(words), **metrics)


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    print(json.dumps(replay(folder), indent=2))

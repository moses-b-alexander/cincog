"""Controlled C4 receiver guesses. Run or check a fixed local pilot from its manifest."""

import argparse
from collections import Counter
import json
from pathlib import Path

from framework_lab.domain import WORDS
from framework_lab.objects import Decision, Field, Form, Session, View
from framework_lab.providers import LocalOllama


TARGET = "firewood"
MODELS = ("phi4-mini:3.8b", "granite3.3:2b")
SEEDS_PER_CELL = 8
TEMPERATURE = 0.7
FOCAL = ("fireball", "firewood", "firework")
INSTRUCTION = (
    "An eight-letter word was selected from the word bank. Your clue contains either "
    "the whole word, its first four letters, its last four letters, or its letters at "
    "positions 1, 3, 5 and 7 in that order (counting from 1). Choose the original "
    "word from the bank. Recovery succeeds when your guess matches it exactly."
)


def deliveries(word):
    return {"whole": word, "prefix": word[:4], "suffix": word[4:], "alternating": word[::2]}


def decision(fragment):
    view = View("C", {"fragment": fragment},
                {"metric": "exact_recovery", "direction": "maximize", "horizon": 1},
                INSTRUCTION)
    return Decision(view, (Form("choose_word", (Field("word", WORDS),)),))


def schedule():
    """Rotate condition and model order by block. Every trial has its own seed and context."""
    rows = []
    fragments = deliveries(TARGET)
    arms = list(fragments)
    for block in range(SEEDS_PER_CELL):
        models = MODELS if block % 2 == 0 else MODELS[::-1]
        for model in models:
            for offset in range(len(arms)):
                arm = arms[(block + offset) % len(arms)]
                idx = len(rows) + 1
                rows.append({"id": f"trial-{idx:03}", "block": block + 1,
                             "model": model, "arm": arm, "fragment": fragments[arm],
                             "seed": 320000 + idx})
    return rows


def save(path, obj):
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    pending.replace(path)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def plan():
    return {"version": 1, "target": TARGET, "word_bank": list(WORDS),
            "prompt": INSTRUCTION, "temperature": TEMPERATURE, "models": list(MODELS),
            "assignments_per_cell": SEEDS_PER_CELL, "assignments": schedule()}


def execute(row, provider):
    session = Session(provider)
    command = session.ask(row["id"], decision(row["fragment"]))
    guess = dict(command.arguments)["word"] if command else None
    return session.trace({"guess": guess, "exact": guess == TARGET if command else None})


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    manifest = plan()
    save(out / "manifest.json", manifest)
    bindings = {}
    for model in MODELS:
        descriptor = LocalOllama(model, 0, temperature=TEMPERATURE).identity()
        bindings[model] = {k: v for k, v in descriptor.items() if k != "seed"}
    save(out / "models.json", bindings)
    for row in manifest["assignments"]:
        provider = LocalOllama(row["model"], row["seed"], temperature=TEMPERATURE)
        trace = execute(row, provider)
        save(out / (row["id"] + ".json"), {
            "assignment": row, "binding": {**bindings[row["model"]], "seed": row["seed"]},
            **trace, "wire": provider.wire,
        })
    return check(out)


def verify(row, record, binding):
    """Reconcile issued data, model settings, assistant text, admission and score offline."""
    if row != record["assignment"] or record["binding"] != {**binding, "seed": row["seed"]}:
        raise ValueError("assignment or binding mismatch")
    attempts = record["decisions"][0]["attempts"]
    wires = record["wire"]
    if len(attempts) != len(wires):
        raise ValueError("attempt and transport counts disagree")
    form = decision(row["fragment"])
    admitted = None
    status = "exhausted"
    if len(attempts) not in (1, 2):
        raise ValueError("expected one or two attempts")
    for index, (attempt, wire) in enumerate(zip(attempts, wires), 1):
        request = {**form.request(), "attempt": index}
        body = wire["body"]
        visible = {k: v for k, v in request.items() if k != "schema"}
        messages = [{"role": "system", "content": "Return one JSON action matching this schema. "
                     + json.dumps(request["schema"], separators=(",", ":"))},
                    {"role": "user", "content": json.dumps(visible, separators=(",", ":"))}]
        if (attempt["request"] != request or body["format"] != request["schema"]
                or body["messages"] != messages or body["model"] != row["model"]
                or body["options"] != {"seed": row["seed"], "temperature": TEMPERATURE,
                                       "num_ctx": binding["context"], "num_predict": binding["output_tokens"]}):
            raise ValueError("receiver prompt or wire options disagree")
        if "error" in wire:
            if index != len(wires) or attempt["raw"] is not None:
                raise ValueError("unexpected state after service error")
            status = "service_failure"
            break
        envelope = json.loads(wire["response"])
        content = envelope["message"]["content"]
        if (wire["status"] != 200 or envelope["model"] != row["model"]
                or envelope["done"] is not True or content != attempt["raw"]):
            raise ValueError("unexpected model receipt")
        admitted = form.admit(content)
        if admitted is not None:
            if index != len(wires):
                raise ValueError("retry after admission")
            status = "accepted"
            break
    if status == "exhausted" and len(wires) != 2:
        raise ValueError("exhaustion before allowed retry")
    event = record["decisions"][0]
    action = admitted.as_dict() if admitted else None
    guess = action["args"]["word"] if action else None
    expected_result = {"guess": guess, "exact": guess == TARGET if action else None}
    if (len(record["decisions"]) != 1 or event["id"] != row["id"] or event["status"] != status
            or event["action"] != action or record["result"] != expected_result):
        raise ValueError("admission or result mismatch")


def summarize(pairs):
    words = Counter()
    status = Counter()
    attempts = exact = 0
    for row, record in pairs:
        if record is None:
            status["not_started_or_unrecorded"] += 1
            continue
        event = record["decisions"][0]
        count = len(event["attempts"])
        attempts += count
        if event["status"] == "accepted":
            status["accepted_first" if count == 1 else "accepted_on_retry"] += 1
            words[record["result"]["guess"]] += 1
            exact += int(record["result"]["exact"])
        else:
            status[event["status"]] += 1
    failed = status["service_failure"] + status["exhausted"]
    return {"planned": len(pairs), "attempts": attempts,
            "accepted_first": status["accepted_first"], "accepted_on_retry": status["accepted_on_retry"],
            "failed": failed, "exhausted": status["exhausted"], "service_failure": status["service_failure"],
            "not_started_or_unrecorded": status["not_started_or_unrecorded"],
            "guess_counts": dict(words.most_common()), "focal_counts": {w: words[w] for w in FOCAL},
            "other_valid": sum(n for w, n in words.items() if w not in FOCAL), "exact": exact}


def check(out):
    manifest = load(out / "manifest.json")
    if manifest != plan():
        raise ValueError("manifest differs from this fixed study")
    bindings = load(out / "models.json")
    pairs = []
    for row in manifest["assignments"]:
        path = out / (row["id"] + ".json")
        record = load(path) if path.exists() else None
        if record is not None:
            try:
                verify(row, record, bindings[row["model"]])
            except (ValueError, KeyError, IndexError) as exc:
                raise ValueError(f"{row['id']}: {exc}") from exc
        pairs.append((row, record))
    result = {"by_model": {}, "pooled_across_models": {}}
    for arm, fragment in deliveries(TARGET).items():
        matching = [(r, d) for r, d in pairs if r["arm"] == arm]
        result["pooled_across_models"][fragment] = summarize(matching)
        for model in MODELS:
            result["by_model"].setdefault(model, {})[fragment] = summarize(
                [(r, d) for r, d in matching if r["model"] == model])
    save(out / "summary.json", result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["run", "check"])
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    summary = (run if args.mode == "run" else check)(args.output)
    print(json.dumps(summary["by_model"], indent=2))

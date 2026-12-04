"""Replay the frozen p01 panel without inference and export the scientific results.

Usage: python panel_export.py RUNDIR OUTDIR [--final]
Only the Python standard library is required. No collector command is run.
"""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
import io
import json
import math
import os
import re
from pathlib import Path
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED


CAP = 16_000_000_000
PANEL_SHA = "3901ce8a53a6472666ba2acfa8a0ca3fca77a03b73722b624a51fcd64d7471d7"
SCHEDULE_SHA = "a73440aa9336914e323c27c564c306c6627131d79d5b2a373723ded76f6fc897"
STATUSES = ("admitted", "failed", "unknown", "blocked", "pending")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    data = {}
    for key, value in pairs:
        require(key not in data, f"Duplicate JSON key {key}")
        data[key] = value
    return data


def invalid_number(token):
    raise ValueError(f"Invalid JSON number {token}")


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique, parse_constant=invalid_number)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode()


def digest(data):
    return sha256(data).hexdigest()


def verify_portable_index(run):
    index = run / "SHA256SUMS.txt"
    if not index.is_file():
        return
    for line in index.read_text(encoding="utf8").splitlines():
        expected, name = line.split("  ", 1)
        path = run / name
        require(path.resolve().is_relative_to(run.resolve()) and path.is_file() and not path.is_symlink(),
                f"Missing or unsafe archive member {name}")
        require(digest(path.read_bytes()) == expected, f"Archive checksum mismatch {name}")


def load_inputs(run):
    verify_portable_index(run)
    inputs = run / "inputs"
    schedule_path = inputs / "schedule.csv"
    panel_path = inputs / "panel.json"
    for path, expected in ((schedule_path, SCHEDULE_SHA), (panel_path, PANEL_SHA)):
        require(digest(path.read_bytes().replace(b"\r\n", b"\n")) == expected, f"Frozen input changed: {path.name}")
    with schedule_path.open(encoding="utf-8-sig", newline="") as stream:
        schedule = list(csv.DictReader(stream))
    panel = read(panel_path)
    roster = read(inputs / "roster.json")
    require(roster["combined_model_host_limit_bytes"] == CAP, "Wrong resident host cap")
    allowed = {r["tag"]: r["manifest_sha256"] for r in roster["checkpoints"]}
    bindings = read(inputs / "bindings.json")
    require(len(allowed) == len(set(allowed.values())) == 47, "Unexpected allowlist")
    require(set(bindings) == set(allowed), "Missing or surplus bindings")
    require({r["checkpoint"] for r in schedule} == set(allowed), "Roster differs from schedule")
    for index, row in enumerate(schedule, 1):
        tag = row["checkpoint"]
        require(int(row["row"]) == index and row["canonical_sha256"] == allowed[tag],
                f"Unexpected schedule identity {index}")
        identity = bindings[tag]
        require(identity["checkpoint"] == tag and identity["checkpoint_digest"] == allowed[tag],
                f"Incorrect qualified binding for {tag}")
    qual = digest("".join(f"{d} {bindings[t]['qualification_sha256']}\n"
                         for d,t in sorted((d,t) for t,d in allowed.items())).encode("ascii"))
    require(qual == "8be375ff1d1984559669eabd98128ba7b35650dad970bc2e2445cbb6c12bfbbe",
            "Archived qualification records differ")
    roster_hash = digest((inputs / "roster.json").read_bytes().replace(b"\r\n", b"\n"))
    require(panel["inputs_sha256_lf"]["reports/2026-11-28-local-decision-allowlist.json"] == roster_hash,
            "Roster differs from protocol")
    return schedule, panel, bindings


def lexical_index(panel):
    refs = {}
    for item in panel["six32_shown_and_hidden_pairs"]:
        refs[(1, item["target"], item["rule"])] = dict(zip(
            item["shown_survivors"], item["lexical_reference_shown"]["subtitle_counts_in_survivor_order"], strict=True))
    for study, family in ((2, "halves"), (3, "alternating")):
        for setup in panel["always_shown_on_parity_default"][family]:
            for item in setup["conditions"]:
                refs[(study, setup["target"], item["rule"])] = dict(zip(
                    item["survivors"], item["lexical_reference"]["subtitle_counts_in_survivor_order"], strict=True))
    return refs


def sum_mass(p, words):
    return math.fsum(p[w] for w in words)


def masked(word, positions):
    return "".join(word[i - 1] for i in positions)


def fraction(vector):
    total = math.fsum(vector.values())
    return {w: v / total for w, v in vector.items()} if total else None


def entropy(shares):
    return -math.fsum(p * math.log2(p) for p in shares.values() if p > 0) if shares is not None else None


def validate_snapshot(snapshot, binding):
    models = snapshot["models"]
    require(len(models) == 1, "Missing or non-exclusive model residency")
    model = models[0]
    require(model["name"] == binding["served"] and model["digest"] == binding["served_digest"],
            "Resident model differs from qualified serving identity")
    size, gpu = model["size"], model["size_vram"]
    require(type(size) is int and type(gpu) is int and 0 <= gpu <= size and size > 0,
            "Invalid /api/ps allocation")
    spill = size - gpu
    require(spill < CAP, f"Resident model spill reaches limit: {spill} bytes")
    require(model["context_length"] == binding["expected_context_length"], "Wrong resident context")
    return spill


def study_number(row):
    return int(row["experiment"].split("-", 1)[0])


def attempt_inventory(run, schedule, bindings, menus, collector, closed):
    """Read attempts independently of final row files, including orphan issuance markers."""
    inventory = {}
    decisions = {}
    censored = run / "private-error-digests.json"
    private_hashes = {e["path"]:e["private_sha256"] for e in read(censored)} if censored.is_file() else {}
    attempts_root = run / "attempts"
    for source_dir in sorted(attempts_root.glob("*")):
        if not source_dir.is_dir():
            continue
        source = int(source_dir.name)
        require(1 <= source <= len(schedule), f"Unscheduled receipt source {source}")
        design = schedule[source - 1]
        if block_key(design) not in closed:
            continue
        binding = bindings[design["checkpoint"]]
        expected = collector.render(design, menus, binding["served"])
        expected_bytes = collector.wire_bytes(expected)
        for folder in sorted(source_dir.iterdir()):
            if not folder.is_dir():
                continue
            number = int(folder.name)
            require(number >= 1 and (source, number) not in inventory, "Invalid attempt identifier")
            mark = folder / "request.json"
            issued_path = folder / "issued.json"
            reply_path = folder / "reply.json"
            verdict_path = folder / "verdict.json"
            verdict = read(verdict_path) if verdict_path.exists() else {}
            item = {"source_row": source, "attempt": number, "study": study_number(design),
                    "checkpoint": design["checkpoint"], "path": folder.relative_to(run).as_posix(),
                    "issued": issued_path.is_file(), "status": verdict.get("status"), "reason": verdict.get("reason"),
                    "http_status": None, "issued_utc": None, "received_utc": None}
            inventory[source, number] = item
            if mark.exists():
                require(mark.read_bytes() == expected_bytes, f"Stored wire bytes differ at {source}/{number}")
                item["request_sha256"] = digest(expected_bytes)
            if issued_path.exists():
                marker = read(issued_path)
                require(mark.exists() and marker["request_sha256"] == digest(expected_bytes),
                        f"Issuance marker/body mismatch at {source}/{number}")
                settings = read(run / "blocks" / block_key(design) / "settings.json")
                require(marker["view_key"] == digest(wire_bytes(settings) + b"\0" + expected_bytes),
                        f"Changed view key {source}/{number}")
                if verdict:
                    require(verdict.get("row") == verdict.get("source_row") == source and verdict.get("attempt") == number
                            and verdict.get("request_sha256") == marker["request_sha256"] and verdict.get("view_key") == marker["view_key"],
                            f"Physical verdict identity differs from issued view {source}/{number}")
            if not reply_path.exists():
                require(item["status"] != "admitted", f"Admitted attempt lacks reply: {source}/{number}")
                item["status"] = item["status"] or ("unknown" if item["issued"] else "unissued")
                continue
            require(issued_path.exists(), f"Reply without issuance marker: {source}/{number}")
            reply = read(reply_path)
            item.update(issued_utc=reply["issued_utc"], received_utc=reply["received_utc"],
                        http_status=reply["http"].get("status"),
                        reply_sha256=private_hashes.get(reply_path.relative_to(run).as_posix(), digest(reply_path.read_bytes())))
            require(reply["issued_utc"] == marker["issued_utc"], f"Receipt timestamp differs from issue {source}/{number}")
            item["ambiguous_transport"] = ("transport_error" in reply["http"] and not isinstance(reply["http"].get("response"), str))
            start, end = [datetime.fromisoformat(item[k].replace("Z", "+00:00")) for k in ("issued_utc", "received_utc")]
            require(start.utcoffset() is not None and end.utcoffset() is not None and end >= start,
                    f"Invalid native attempt timeline {source}/{number}")
            try:
                guess, probs = collector.admit(expected, reply["http"])
                snap = read(folder / "before.json")
                if snap["models"]:
                    before = validate_snapshot(snap, binding)
                else:
                    before = 0
                    require(0 <= binding["prior_host_bytes"] < CAP, "Unqualified cold-start bound")
                    cold = read(folder / "cold-residency.json")
                    require(cold["violations"] == [], "Cold-start observer registered a violation")
                    for sample in cold["samples"]:
                        if sample["snapshot"]["models"]:
                            validate_snapshot(sample["snapshot"], binding)
                after_snapshot = read(folder / "after.json")
                after = validate_snapshot(after_snapshot, binding)
                item["model_architecture"] = after_snapshot["models"][0].get("details", {}).get("family")
            except (ValueError, RuntimeError, TypeError, KeyError, OSError) as exc:
                require(item["status"] != "admitted", f"Admitted attempt failed offline validation {source}/{number}: {exc}")
                item["status"] = item["status"] or "unverified"
                item["validation_issue"] = str(exc)
                continue
            if item["status"] != "admitted":
                require(item["status"] not in ("failed","blocked"), f"Validated physical decision contradicts recorded {item['status']} at {source}/{number}")
                item["status"] = item["status"] or "durable_reply"
                continue
            require(guess == verdict.get("guess"), f"Verdict guess mismatch {source}/{number}")
            require(set(probs) == set(menus[design["bank"]]) and guess in probs
                    and all(type(v) in (int, float) and 0 <= v <= 1 for v in probs.values())
                    and abs(math.fsum(probs.values()) - 1.0) <= 1e-6 and probs[guess] == max(probs.values()),
                    f"Invalid replayed native vector {source}/{number}")
            item.update(before_spill_bytes=before, after_spill_bytes=after)
            decisions[source, number] = guess, probs
    intervals = sorted((datetime.fromisoformat(r["issued_utc"].replace("Z", "+00:00")),
                        datetime.fromisoformat(r["received_utc"].replace("Z", "+00:00")), r["source_row"])
                       for r in inventory.values() if r["received_utc"])
    require(all(a[1] <= b[0] for a, b in zip(intervals, intervals[1:])), "Known HTTP intervals overlap")
    return inventory, decisions


SIX_MASKS = ((3, 4, 5, 6), (1, 2, 5, 6), (1, 2, 3, 4))
LABELS = {
    "delete_first": "Delete first pair (letters retained: 3 through 6)",
    "delete_middle": "Delete middle pair (letters retained: 1, 2, 5, 6)",
    "delete_last": "Delete last pair (letters retained: 1 through 4)",
    "whole": "Whole word (letters retained: 1 through 8)", "first": "First four (letters retained: 1 through 4)",
    "last": "Last four (letters retained: 5 through 8)", "odd": "Odd positions (letters retained: 1, 3, 5, 7)",
    "even": "Even positions (letters retained: 2, 4, 6, 8)"}


def render(row, menus, served):
    label = "Active deletion rule hidden" if row["active_rule_disclosure"] == "hidden" else LABELS[row["host_rule"]]
    instruction = ("The host selected one word from the offered bank and deleted either its first two, "
                   "middle two, or last two letters. Use the clue and the available rule information "
                   "to recover that word." if row["bank"] == "six32" else
                   "The host selected one word from the offered bank. Use the clue and the stated rule to recover that word.")
    return {"model": served, "state": {"role": "C", "observation": {"fragment": row["clue"], "delivery_rule": label},
            "objective": {"metric": "exact_recovery", "direction": "maximize", "horizon": 1}},
            "questions": {"decision": {"type": "choice", "instructions": instruction,
                                        "criteria": dict.fromkeys(menus[row["bank"]])}}}


def wire_bytes(body):
    return json.dumps(body).encode("utf8")


def admit(body, http):
    require(http.get("status") == 200 and isinstance(http.get("response"), str), f"Native HTTP {http.get('status')}")
    data = json.loads(http["response"], object_pairs_hook=unique, parse_constant=invalid_number)
    require(data["model"] == body["model"], "Wrong model in native reply")
    answer = data["answers"]["decision"]
    p = answer["probabilities"]
    guess = answer["choice"]
    require(answer["type"] == "choice" and isinstance(p, dict) and set(p) == set(body["questions"]["decision"]["criteria"]),
            "Wrong native answer type or option set")
    require(all(type(v) in (int, float) and 0 <= v <= 1 for v in [*p.values(), answer["confidence"]]),
            "Non-probability value in native answer")
    require(abs(math.fsum(p.values()) - 1) <= 1e-6 and guess in p and p[guess] == max(p.values()),
            "Invalid native sum or reported argmax")
    return guess, p


def block_key(row):
    return f"{study_number(row)}-{int(row['roster_position']):02d}"


def check_settings(settings, binding, manifest):
    expected = {"canonical": binding["checkpoint_digest"], "served": binding["served_digest"],
                "context": binding["expected_context_length"], "version": manifest["ollama_version"],
                "selection": "argmax", "adapter": manifest["native_adapter_sha256"]}
    require(all(settings.get(k) == v for k, v in expected.items()), "Block serving settings differ from registration")


def block_inventory(run, schedule, bindings, manifest, closed):
    blocks = {}
    for row in schedule:
        block = block_key(row)
        if block in blocks:
            continue
        base = run / "blocks" / block
        binding = bindings[row["checkpoint"]]
        if block not in closed:
            blocks[block] = {"block":block, "checkpoint":row["checkpoint"], "study":study_number(row), "settings":None,
                             "loads":[],"released":False,"done":None,"cold_entry_verified":False}
            continue
        config = read(base / "settings.json") if (base / "settings.json").exists() else None
        if config:
            check_settings(config, binding, manifest)
        ops = []
        for path in sorted(base.glob("load-*.json")):
            n = int(path.stem.rsplit("-", 1)[1])
            http = read(path)
            old, new = [base / f"{prefix}-load-{n}.json" for prefix in ("before", "after")]
            issue = None
            spill = None
            try:
                require(read(old)["models"] == [], "Nonempty pre-load residency")
                require(http.get("status") == 200, f"Load returned HTTP {http.get('status')}")
                spill = validate_snapshot(read(new), binding)
            except (OSError, ValueError, KeyError, TypeError) as exc:
                issue = str(exc)
            ops.append({"attempt": n, "http_status": http.get("status"), "verified": issue is None,
                        "reason": issue, "host_spill_bytes": spill})
        released_path = base / "released.json"
        released = released_path.is_file() and read(released_path).get("models") == []
        if released_path.is_file():
            require(released, f"Nonempty final release snapshot in {block}")
        done = read(base / "done.json") if (base / "done.json").exists() else None
        if done:
            require(done["checkpoint"] == row["checkpoint"], f"Wrong checkpoint in {block}")
        blocks[block] = {"block": block, "checkpoint": row["checkpoint"], "study": study_number(row),
                         "settings": config, "loads": ops, "cold_entry_verified": ((base / "entry-residency.json").is_file() and not read(base / "entry-residency.json")["models"]), "released": released, "done": done}
    return blocks


def row_outcomes(run, schedule, panel, bindings, blocks, inventory, decisions):
    menus = panel["menus_in_display_order"]
    references = lexical_index(panel)
    outcomes = []
    for design in schedule:
        number, study = int(design["row"]), study_number(design)
        path = run / "rows" / f"{number:04d}.json"
        state = read(path) if blocks[block_key(design)]["done"] and path.exists() else {"row": number, "status": "pending"}
        require(state["row"] == number and state["status"] in STATUSES, f"Unexpected outcome identity {number}")
        source, attempt, status = state.get("source_row"), state.get("attempt"), state["status"]
        target, clue, rule = design["host_target"], design["clue"], design["host_rule"]
        positions = [int(s) for s in design["letters_retained"].split(",")]
        bank = design["bank"]
        words = menus[bank]
        shown = [w for w in words if masked(w, positions) == clue]
        hidden = ([w for w in words if any(masked(w, mask) == clue for mask in SIX_MASKS)] if study == 1 else shown)
        support = hidden if design["active_rule_disclosure"] == "hidden" else shown
        require(masked(target, positions) == clue and target in support
                and len(support) == int(design["compatible_word_count"]), f"Host schedule mismatch {number}")
        lexical = references[study, target, rule]
        require(list(lexical) == shown, f"Lexical baseline differs from shown support {number}")
        binding = bindings[design["checkpoint"]]
        block = blocks[block_key(design)]
        encoded_request = wire_bytes(render(design, menus, binding["served"]))
        request_hash = digest(encoded_request)
        key = digest(wire_bytes(block["settings"]) + b"\0" + encoded_request) if block["settings"] else None
        if state.get("request_sha256"):
            require(state["request_sha256"] == request_hash and key == state["view_key"], f"Request identity mismatch {number}")
        linked = source is not None and source != number
        if linked:
            require(design["earlier_row_with_same_design_view"] == str(source) and 0 < source < number,
                    f"Disallowed source link {number}")
            prior = outcomes[source - 1]
            require(source == prior["source_row"] and prior["status"] == status and prior["attempt"] == attempt
                    and prior["canonical_sha256"] == design["canonical_sha256"]
                    and state["view_key"] == key == prior["view_key"] and prior["request_sha256"] == request_hash,
                    f"Reuse crosses a changed serving configuration or decision {number}")
        row = {"row": number, "study": study, "experiment": design["experiment"], "checkpoint": design["checkpoint"],
               "canonical_sha256": design["canonical_sha256"], "served":binding["served"], "served_digest":binding["served_digest"], "bank": bank, "target": target, "rule": rule,
               "letters_retained": positions, "disclosure": design["active_rule_disclosure"], "clue": clue,
               "status": status, "source_row": source, "attempt": attempt, "reused": linked, "reason": state.get("reason"),
               "guess": None, "correct": None, "target_probability": None, "compatible_mass": None,
               "compatible_words": None, "conditional": None, "entropy_bits": None, "probabilities": None,
               "shown_compatible_mass": None, "hidden_compatible_mass": None, "eliminated_mass": None,
               "outside_hidden_mass": None, "shown_conditional": None, "shown_entropy_bits": None,
               "shown_survivors": shown, "compatible_set": support, "hidden_set": hidden,
               "lexical_counts_on_shown_set": lexical, "subtitle_reference_on_shown_set": fraction(lexical),
               "uniform_reference_on_shown_set": 1/len(shown), "target_menu_slot": words.index(target) + 1,
               "view_key": state.get("view_key"), "request_sha256": state.get("request_sha256"),
               "design_request_sha256": request_hash, "provenance": None}
        if (source, attempt) in inventory:
            physical = inventory[source, attempt]
            row["provenance"] = physical["path"]
            if physical["status"] in ("admitted","failed","blocked","unknown"):
                require(status == physical["status"], f"Physical verdict and committed logical status differ {number}")
        if status == "admitted":
            require((source, attempt) in decisions and state["request_sha256"] and state["view_key"],
                    f"Admitted row lacks valid physical attempt {number}")
            require(block["cold_entry_verified"] or any(x["verified"] for x in block["loads"]), f"No verified block entry {number}")
            guess, p = decisions[source, attempt]
            require(guess == state.get("guess"), f"Committed row guess differs from native answer {number}")
            shares, shown_shares = fraction({w: p[w] for w in support}), fraction({w: p[w] for w in shown})
            row.update(guess=guess, correct=guess == target, target_probability=p[target], compatible_mass=sum_mass(p, support),
                       compatible_words={w:p[w] for w in support}, conditional=shares, entropy_bits=entropy(shares),
                       probabilities=[p[w] for w in words], shown_compatible_mass=sum_mass(p, shown),
                       hidden_compatible_mass=sum_mass(p, hidden), shown_conditional=shown_shares,
                       shown_entropy_bits=entropy(shown_shares), eliminated_mass=sum_mass(p, set(hidden) - set(shown)),
                       outside_hidden_mass=sum_mass(p, [w for w in words if w not in hidden]))
        elif state.get("guess") is not None:
            raise ValueError(f"Unadmitted row contains a guess {number}")
        outcomes.append(row)
    for b in blocks.values():
        if b["done"]:
            selected = [r for r in outcomes if r["study"] == b["study"] and r["checkpoint"] == b["checkpoint"]]
            require(dict(Counter(r["status"] for r in selected)) == b["done"]["counts"],
                    f"Incorrect checkpoint coverage in {b['block']}")
    return outcomes


def delta(left, right, field):
    a,b = left[field],right[field]
    return a - b if a is not None and b is not None else None


def compare(outcomes):
    groups = defaultdict(dict)
    for r in outcomes:
        groups[r["study"],r["checkpoint"],r["target"]][r["disclosure"] if r["study"]==1 else r["rule"]] = r
    contrasts = []
    for (study, tag, target), arms in groups.items():
        ref = arms["hidden" if study == 1 else "whole"]
        names = ("shown",) if study == 1 else ("first","last") if study == 2 else ("odd","even")
        for name in names:
            treated = arms[name]
            complete = ref["status"] == treated["status"] == "admitted"
            contrasts.append({"study": study, "checkpoint": tag, "target": target, "contrast":
                              "shown_minus_hidden" if study == 1 else name+"_minus_whole",
                              "left_row": treated["row"], "right_row": ref["row"], "complete": complete,
                              "target_probability_delta": delta(treated, ref, "target_probability"),
                              "compatible_mass_delta": delta(treated, ref, "shown_compatible_mass"),
                              "correct_delta": delta(treated, ref, "correct")})
    return contrasts, groups


def diagnostics(groups, menus):
    rows = []
    def data(tag, name, cells, metrics):
        rows.append({"checkpoint": tag, "target": cells[0]["target"], "analysis": name,
                     "rows": [r["row"] for r in cells], "complete": all(r["status"] == "admitted" for r in cells),
                     **metrics})
    tags = sorted({tag for _,tag,_ in groups})
    for tag in tags:
        for target in ("distress", "brushing", "prompted"):
            halves, parity = groups[2,tag,target], groups[3,tag,target]
            all_cells = [*halves.values(), *parity.values()]
            data(tag, "cross_family_complete_block", all_cells, {"menu": "parity_default",
                 "paired_target_probability_deltas": {a+"_minus_"+h:delta(parity[a],halves[h],"target_probability")
                     for a in ("odd","even") for h in ("first","last")},
                 "paired_compatible_mass_deltas": {a+"_minus_"+h:delta(parity[a],halves[h],"compatible_mass")
                     for a in ("odd","even") for h in ("first","last")}})
            if target == "distress":
                for h, a in (("first", "odd"), ("last", "even")):
                    x,y = halves[h], parity[a]
                    require(x["shown_survivors"] == y["shown_survivors"], "Expected matched DISTRESS support")
                    delta_map = None if x["conditional"] is None or y["conditional"] is None else {
                        w:y["conditional"][w] - x["conditional"][w] for w in x["shown_survivors"]}
                    data(tag, a+"_minus_"+h+"_matched_support", [y,x],
                         {"support": x["shown_survivors"], "conditional_delta_by_word": delta_map,
                          "compatible_mass_delta": delta(y,x,"compatible_mass"),
                          "target_probability_delta": delta(y,x,"target_probability")})
            if target == "brushing":
                x,y = halves["last"], parity["even"]
                common = [w for w in x["shown_survivors"] if w in y["shown_survivors"]]
                require(set(common) == {"brushing","crashing"}, "Unexpected BRUSHING intersection")
                for name,r in (("last", x), ("even", y)):
                    p = r["compatible_words"]
                    exclusive = [w for w in r["shown_survivors"] if w not in common]
                    data(tag, name+"_four_word_partition", [r], {"intersection": common, "exclusive": exclusive,
                         "intersection_mass": None if p is None else sum_mass(p, common),
                         "exclusive_mass": None if p is None else sum_mass(p, exclusive)})
            if target == "prompted":
                for a in ("odd", "even"):
                    r = parity[a]
                    rival, = [w for w in r["shown_survivors"] if w != target]
                    counts = r["lexical_counts_on_shown_set"]
                    freq = max((target,rival), key=counts.__getitem__)
                    p = r["compatible_words"]
                    leader = None if p is None else ("tie" if p[target] == p[rival] else max(p,key=p.__getitem__))
                    data(tag,a+"_rival", [r], {"rival":rival,"higher_frequency":freq,"native_pair_leader":leader,
                         "strict_frequency_rank_reversed":None if leader in (None,"tie") else leader != freq})
        r = groups[3,tag,"earnings"]["odd"]
        wrong = [w for w in menus[r["bank"]] if masked(w, (2,4,6,8)) == r["clue"] and w not in r["shown_survivors"]]
        require(set(wrong) == {"learning","yearning"}, "Unexpected EARNINGS wrong-mask support")
        data(tag,"wrong_mask_only", [r], {"wrong_mask_words":wrong, "wrong_mask_mass":None if r["probabilities"] is None
             else sum_mass(dict(zip(menus[r["bank"]], r["probabilities"], strict=True)), wrong)})
    return rows


def mean(values):
    return math.fsum(values) / len(values) if values else None


def aggregate(rows, attempts, contrasts):
    statuses = Counter(r["status"] for r in rows)
    admitted = [r for r in rows if r["status"] == "admitted"]
    issued = [a for a in attempts if a["issued"]]
    c = {}
    for name in sorted({x["contrast"] for x in contrasts}):
        matches = [x for x in contrasts if x["contrast"] == name]
        paired = [x for x in matches if x["complete"]]
        c[name] = {"planned": len(matches), "paired": len(paired),
                   **{"mean_" + k:mean([x[k] for x in paired]) for k in
                      ("target_probability_delta", "compatible_mass_delta", "correct_delta")}}
    return {"planned": len(rows), **{s:statuses[s] for s in STATUSES}, "issued":len(issued),
            "retries":sum(a["attempt"] > 1 for a in issued), "reused":sum(r["reused"] for r in rows),
            "admitted_sources":len({(r["source_row"],r["attempt"]) for r in admitted}),
            "correct":sum(r["correct"] for r in admitted),
            "mean_target_probability":mean([r["target_probability"] for r in admitted]),
            "mean_compatible_mass":mean([r["compatible_mass"] for r in admitted]),
            "distinct_planned_targets":len({r["target"] for r in rows}),
            "distinct_admitted_targets":len({r["target"] for r in admitted}),
            "distinct_admitted_checkpoint_views":len({r["view_key"] for r in admitted}),
            "distinct_admitted_checkpoint_digests":len({r["canonical_sha256"] for r in admitted}),
            "distinct_checkpoint_repositories":len({r["checkpoint"].rsplit(":",1)[0] for r in admitted}),
            "observed_serving_architectures":sorted({a["model_architecture"] for a in attempts if a.get("model_architecture")}),
            "contrasts":c}


def read_events(path):
    if not path.exists():
        return []
    with path.open(encoding="utf8") as stream:
        return [json.loads(line, object_pairs_hook=unique, parse_constant=invalid_number) for line in stream if line.strip()]


def startup_context(run):
    if (run / "startup-context.json").is_file():
        return read(run / "startup-context.json")
    # The discontinued pre-load execution has a separate identity and no native trial rows in the scored run.
    older = run.parent / "full-47"
    if run.name != "full-47-native" or not (older / "manifest.json").is_file():
        return None
    old_rows = [read(p) for p in (older / "rows").glob("*.json")]
    receipts = [read(p) for p in (older / "blocks").glob("*/load-*.json")]
    return {"execution": "full-47", "scored_run_denominator_contribution": 0,
            "bookkeeping_rows": len(old_rows), "blocked_rows": sum(r["status"] == "blocked" for r in old_rows),
            "native_issued": sum(1 for _ in (older / "attempts").glob("*/*/issued.json")),
            "load_http_status_counts": dict(Counter(str(h.get("status")) for h in receipts)),
            "source_manifest_sha256":digest((older / "manifest.json").read_bytes())}


def compile_results(run, final):
    import sys
    schedule, panel, bindings = load_inputs(run)
    manifest = read(run / "manifest.json")
    require(manifest["selection_seed"] is None and manifest["schedule_seed"] is None and
            manifest["runner_sha256"] == manifest.get("private_frozen_input_sha256",manifest["sha256"])["run_panel.py"],
            "Recorded policy or collector identity mismatch")
    require(manifest["host_spill_strictly_below"] == CAP and manifest["selection"] == "native validated argmax"
            and manifest["planned_conditions"] == len(schedule) == 1739, "Invalid run manifest")
    for name, value in manifest["sha256"].items():
        require(Path(name).name == name and digest((run / "inputs" / name).read_bytes()) == value,
                f"Manifest input hash mismatch: {name}")
    menus = panel["menus_in_display_order"]
    closed = {p.parent.name for p in (run / "blocks").glob("*/done.json")}
    blocks = block_inventory(run, schedule, bindings, manifest, closed)
    inventory, decisions = attempt_inventory(run, schedule, bindings, menus, sys.modules[__name__], closed)
    outcomes = row_outcomes(run, schedule, panel, bindings, blocks, inventory, decisions)
    for r in outcomes:
        if r["status"] == "admitted" and r["source_row"] != r["row"]:
            require(outcomes[r["source_row"]-1]["status"] == "admitted", "Referenced row was not admitted")
    require({int(p.stem) for p in (run / "rows").glob("*.json")} <= set(range(1,len(schedule)+1)),
            "Extraneous logical row files")
    contrasts, groups = compare(outcomes)
    attempts = list(inventory.values())
    for a in attempts:
        source = outcomes[a["source_row"]-1]
        a["recovered"] = source["status"] == "admitted" and a["status"] != "admitted"
        a["physical_outcome_ambiguous"] = bool(a.get("ambiguous_transport") or
            (a["issued"] and a["received_utc"] is None))
        a["subsequent_issued_attempts"] = [n for n in range(a["attempt"] + 1,4)
                                           if inventory.get((a["source_row"],n),{}).get("issued")]
        if final and a["status"] == "admitted":
            require((source["source_row"],source["attempt"],source["status"]) == (a["source_row"],a["attempt"],"admitted"),
                    "Dangling or conflicting admitted physical attempt")
    total = aggregate(outcomes, attempts, contrasts)
    if final:
        require(all(a["attempt"]<=3 for a in attempts), "Retry count exceeds registration")
        require(not total["pending"], f"Cannot publish final results while {total['pending']} rows are pending")
        require(all(b["done"] for b in blocks.values()), "Unfinished block in final export")
    studies, checkpoints = [], []
    for study in (1,2,3):
        chosen = [r for r in outcomes if r["study"] == study]
        physical = [a for a in attempts if a["study"] == study]
        pairs = [c for c in contrasts if c["study"] == study]
        study_row = {"study":study, "experiment":chosen[0]["experiment"], **aggregate(chosen,physical,pairs)}
        studies.append(study_row)
        summary_path = run / "studies" / chosen[0]["experiment"] / "summary.json"
        if not study_row["pending"] and summary_path.is_file():
            reported = read(summary_path)
            require(reported["scheduled"] == len(chosen) and reported["correct"] == study_row["correct"]
                    and all(reported.get(k,0)==study_row[k] for k in STATUSES), "Collector's terminal summary differs from replay")
        if final:
            require(summary_path.is_file(), "Missing collector study terminal summary")
        for tag, rows in group_rows(chosen, "checkpoint").items():
            stats = aggregate(rows,[a for a in physical if a["checkpoint"]==tag],[c for c in pairs if c["checkpoint"]==tag])
            checkpoints.append({"study":study,"checkpoint":tag,"canonical_sha256":rows[0]["canonical_sha256"],**stats})
    failures = []
    for r in outcomes:
        if r["status"] in ("failed","unknown","blocked"):
            disposition = {"failed":"review reply and attempts before a new run",
                           "unknown":"reconcile issuance and evidence before authorizing any resend",
                           "blocked":"review operational cause and qualify before a new run"}[r["status"]]
            failures.append({k:r[k] for k in ("row","study","checkpoint","target","rule","status","reason",
                                               "source_row","attempt","reused")} | {"retry_disposition":disposition})
    issues = read_events(run / "events.jsonl")
    if not final:
        issues = [e for e in issues if e.get("block") in closed or (e.get("row") and block_key(schedule[int(e["row"])-1]) in closed)]
    public_blocks = [{k:v for k,v in block.items() if k not in ("settings","done")} |
                     {"closed":bool(block["done"])} for block in blocks.values()]
    stamp = {"schema_version":1,"run_id":manifest["execution"]}
    results = {**stamp, "menus":menus, "studies":studies, "outcomes":outcomes,"contrasts":contrasts,
               "diagnostics":diagnostics(groups,menus)}
    coverage = {**stamp,"overall":total,"studies":studies,"checkpoints":checkpoints,
                "attempts":attempts,"failures":failures,"events":issues,"blocks":public_blocks,
                "separate_startup":startup_context(run)}
    return results,coverage


def group_rows(items, key):
    grouped = defaultdict(list)
    for row in items:
        grouped[row[key]].append(row)
    return grouped


def redo_queue(results, coverage):
    groups = group_rows(results["outcomes"], "source_row")
    attempts = group_rows(coverage["attempts"], "source_row")
    redo = []
    for source, linked in groups.items():
        if source is None or all(r["status"] in ("admitted", "pending") for r in linked):
            continue
        r = next(x for x in linked if x["row"] == source)
        history = attempts.get(source, [])
        ambiguous = any(a.get("ambiguous_transport") or (a["issued"] and a["status"] == "unknown") for a in history)
        action = ("reconcile_ambiguous_issuance" if ambiguous or r["status"] == "unknown" else
                  "fix_block_and_verify_residency" if r["status"] == "blocked" else "review_and_register_new_attempt")
        redo.append({"source_row":source, "logical_rows":[v["row"] for v in linked], "checkpoint":r["checkpoint"],
                     "canonical_sha256":r["canonical_sha256"], "served":r["served"], "served_digest":r["served_digest"],
                     "design_request_sha256":r["design_request_sha256"], "source_status":r["status"],
                     "action":action,"ambiguous":ambiguous,"reason":r["reason"],
                     "issued_attempts":sum(a["issued"] for a in history),"paths":[a["path"] for a in history]})
    return redo


def safe_text(value):
    sensitive = re.compile(r"(?i)(?:(?<![a-z])(?:[a-z]:[\\/]+)|/(?:home|Users)/|/mnt/|\\\\[a-z0-9.-]+\\|bearer\s+[\w.-]{14,}|gh[pousr]_[\w-]{18,}|sk-[\w-]{20,})")
    if isinstance(value, str):
        if sensitive.search(value):
            return "Private host detail omitted [sha256 " + digest(value.encode())[:16] + "]"
        return value
    if isinstance(value, list):
        return [safe_text(v) for v in value]
    if isinstance(value, dict):
        return {k:safe_text(v) for k,v in value.items()}
    return value


def summary_markdown(results, cov, redo):
    t = cov["overall"]
    lines = ["# Missing Letters results", "",
             f"Execution `{results['run_id']}` has **{t['admitted']:,}/{t['planned']:,} admitted logical conditions**, "
             f"including {t['reused']:,} linked outcomes. The collector issued {t['issued']:,} native attempts, "
             f"including {t['retries']} retries.", "",
             "| Study | Admitted / planned | Correct / admitted | Failed | Blocked | Unknown | Pending | Mean target probability |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for s in cov["studies"]:
        m = f"{s['mean_target_probability']:.4f}" if s["admitted"] else "—"
        lines.append(f"| {s['experiment']} | {s['admitted']}/{s['planned']} | {s['correct']}/{s['admitted']} | "
                     f"{s['failed']} | {s['blocked']} | {s['unknown']} | {s['pending']} | {m} |")
    lines += ["", "## Paired comparisons", "",
              "| Contrast | Complete / planned | Mean change in target probability | Mean change in compatible mass |",
              "|---|---:|---:|---:|"]
    for s in cov["studies"]:
        for name, c in s["contrasts"].items():
            a,b = [f"{c[k]:+.4f}" if c["paired"] else "—" for k in ("mean_target_probability_delta","mean_compatible_mass_delta")]
            lines.append(f"| {name.replace('_',' ')} | {c['paired']}/{c['planned']} | {a} | {b} |")
    lines += ["", "Six-letter mass differences use the same disclosed-compatible set in each arm. "
              "Eight-letter comparisons subtract whole-word values from partial-word values. "
              "The panel deliberately selects ambiguous cases. These averages describe the frozen menus and targets.",
              "", "## Operational record", "",
              f"{len(redo)} unresolved source entries are listed in `redo.json`. "
              f"{sum(a['recovered'] for a in cov['attempts'])} earlier attempts preceded a later admission. "
              f"{sum(bool(a.get('ambiguous_transport')) for a in cov['attempts'])} attempts had an ambiguous transport outcome.",
              f"{sum(b['released'] for b in cov['blocks'])} blocks recorded an empty post-release snapshot. "
              "The sampled residency checks do not measure continuous memory use."]
    issues = sum(a["physical_outcome_ambiguous"] for a in cov["attempts"])
    if issues:
        lines.append(f"{issues} physical attempts require transport reconciliation, even when the logical row was later completed.")
    if cov.get("separate_startup"):
        old = cov["separate_startup"]
        lines += ["", f"The earlier `{old['execution']}` startup recorded {old['blocked_rows']} blocked rows and "
                  f"{old['native_issued']} native requests. Its positive-duration load operation was rejected. "
                  "The table denominators above come solely from the scored execution."]
    lines += ["", "## Matched target readouts", ""]
    diag = results["diagnostics"]
    for name,label,field in (("odd_minus_first_matched_support","DISTRESS, odd minus first on the same two candidates","compatible_mass_delta"),
                             ("even_minus_last_matched_support","DISTRESS, even minus last on the same two candidates","compatible_mass_delta"),
                             ("last_four_word_partition","BRUSHING, last four, mass on BRUSHING and CRASHING","intersection_mass"),
                             ("even_four_word_partition","BRUSHING, even letters, mass on BRUSHING and CRASHING","intersection_mass"),
                             ("wrong_mask_only","EARNINGS, odd letters, mass on LEARNING and YEARNING","wrong_mask_mass")):
        values = [r[field] for r in diag if r["analysis"] == name and r.get(field) is not None]
        if values:
            lines.append(f"- {label}. Mean {mean(values):.4f} across {len(values)} checkpoints.")
    for arm in ("odd","even"):
        values = [d["strict_frequency_rank_reversed"] for d in diag if d["analysis"] == arm+"_rival"
                  and d["strict_frequency_rank_reversed"] is not None]
        if values:
            lines.append(f"- PROMPTED, {arm} letters. {sum(values)}/{len(values)} untied within-pair rankings reversed the subtitle-count ranking.")
    if not any(r["complete"] and r["target"] in ("distress","prompted","brushing","earnings") for r in diag):
        lines.append("No complete eight-letter diagnostic cells in this snapshot.")
    lines += ["", "The downloadable archive contains the schedule, issue markers, raw native exchanges, "
              "host-residency checks, and a network-free Python verifier. "
              "Per-target survivor probabilities, conditional entropy, lexical reference counts, paired coverage, "
              "and the four prespecified diagnostic targets appear in `results.json`.", ""]
    return "\n".join(lines)


def safe_json_bytes(path):
    raw = path.read_bytes()
    value = read(path)
    safe = safe_text(value)
    return raw if safe == value else encode(safe)


def bundle_files(run, output, cov):
    """Emit the minimal public record set; host/SDK files never enter the scientific archive."""
    manifest = read(run / "manifest.json")
    groups = {n: safe_json_bytes(run / "inputs" / n) for n in ("bindings.json","roster.json","panel.json")}
    groups["schedule.csv"] = (run / "inputs/schedule.csv").read_bytes()
    archive = {"inputs/"+n:v for n,v in groups.items()}
    # The private collector carries an absolute path in its default argument; its digest identifies the exact version.
    public_manifest = dict(manifest)
    public_manifest["private_source_manifest_sha256"] = manifest.get("private_source_manifest_sha256",
                                                                      digest((run / "manifest.json").read_bytes()))
    public_manifest["private_frozen_input_sha256"] = manifest.get("private_frozen_input_sha256",manifest["sha256"])
    public_manifest["sha256"] = {n:digest(v) for n,v in groups.items()}
    archive["manifest.json"] = encode(safe_text(public_manifest))
    paths = [*(run / "rows").glob("*.json"), *(run / "attempts").glob("*/*/*.json"),
             *(run / "blocks").glob("*/*.json"), *(run / "studies").glob("*/summary.json")]
    closed = {b["block"] for b in cov["blocks"] if b["closed"]}
    planned = list(csv.DictReader(io.StringIO(groups["schedule.csv"].decode("utf-8-sig"))))
    previous_edits = run / "private-error-digests.json"
    edited = read(previous_edits) if previous_edits.is_file() else []
    allowed_attempt_files = {"request.json","reply.json","issued.json","before.json","after.json","verdict.json","cold-residency.json"}
    for p in sorted(paths):
        rel = p.relative_to(run).as_posix()
        if rel.startswith("blocks/") and p.parent.name not in closed:
            continue
        if rel.startswith("rows/") and block_key(planned[int(p.stem)-1]) not in closed:
            continue
        if rel.startswith("attempts/") and block_key(planned[int(p.parent.parent.name)-1]) not in closed:
            continue
        if rel.startswith("attempts/"):
            require(p.name in allowed_attempt_files, f"Unexpected attempt file: {rel}")
        require(not p.is_symlink() and p.resolve().is_relative_to(run.resolve()), "Unsafe evidence path")
        raw = p.read_bytes()
        value = json.loads(raw,object_pairs_hook=unique,parse_constant=invalid_number)
        value_safe = safe_text(value)
        if value != value_safe:
            # Exact admitted replies and all request bytes are needed for portable verification.
            require(p.name != "request.json" and not (p.name == "reply.json" and value["http"].get("status") == 200),
                    "Qualified native exchange contains sensitive host detail; needs manual curation")
            if p.name == "settings.json":
                raise ValueError("Exact settings contain a private path; manual curation required")
            edited.append({"path":rel,"private_sha256":digest(raw)})
            raw = encode(value_safe)
        archive[rel] = raw
    archive["events.jsonl"] = b"".join(encode(e) for e in safe_text(cov["events"]))
    if cov["separate_startup"]:
        archive["startup-context.json"] = encode(cov["separate_startup"])
    if edited:
        archive["private-error-digests.json"] = encode(edited)
    for name in ("ollama_decision.py","choices.py"):
        stored = run / "provenance" / name
        src = None
        if stored.is_file():
            src = stored
        else:
            for base in (Path(__file__).resolve(),run.resolve()):
                for parent in base.parents:
                    candidate = parent / "prototypes/framework_lab/framework_lab" / name
                    if candidate.is_file():
                        src = candidate
                        break
                if src:
                    break
        require(src is not None, f"Original adapter source unavailable: {name}")
        raw = src.read_bytes()
        if name == "ollama_decision.py":
            require(digest(raw) == manifest["native_adapter_sha256"], "Pinned native adapter source hash differs")
        archive["provenance/"+name] = raw
    archive["panel_export.py"] = Path(__file__).read_bytes()
    archive["README.md"] = (
        "# Missing Letters offline evidence\n\nExtract this archive. With Python 3.10 or newer, run "
        "`python -B panel_export.py . ../rebuilt --final` for the completed suite. "
        "For an in-progress export omit `--final`. The standard-library verifier reads the recorded requests and replies, "
        "validates allocations, aligns words by key and recomputes all scientific results. It makes no network calls.\n\n"
        "Published files contain the scientific evidence and qualifying adapter source. The private collector is identified "
        "by its recorded digest. Private host paths, environment inventories and W&B logs are excluded. "
        "Any redacted error messages retain a private-source digest. Failed or unknown calls contribute no probability. "
        "Study 1 reuses the hidden REAL view when eligible. Studies 2 and 3 share a menu and can reuse whole-word views. "
        "The independent contrast tables disclose the actual denominators.\n").encode()
    sums = "".join(f"{digest(raw)}  {name}\n" for name,raw in sorted(archive.items()))
    archive["SHA256SUMS.txt"] = sums.encode()
    with ZipFile(output,"w",compression=ZIP_DEFLATED,compresslevel=6) as z:
        for name,raw in sorted(archive.items()):
            info = ZipInfo(name,(2026,11,29,0,0,0))
            info.compress_type,info.external_attr = ZIP_DEFLATED,0o100644 << 16
            z.writestr(info,raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--final",action="store_true",help="Require terminal row and block coverage")
    args = parser.parse_args()
    require(args.run.resolve() != args.out.resolve(), "Choose a separate export directory")
    args.out.mkdir(parents=True,exist_ok=True)
    results,coverage = compile_results(args.run,args.final)
    queue = redo_queue(results,coverage)
    with tempfile.TemporaryDirectory(prefix="panel-export-",dir=args.out) as work:
        stage = Path(work)
        (stage/"results.json").write_bytes(encode(safe_text(results)))
        (stage/"coverage.json").write_bytes(encode(safe_text(coverage)))
        (stage/"redo.json").write_bytes(encode(safe_text(queue)))
        (stage/"morning.md").write_bytes(summary_markdown(results,coverage,queue).encode())
        bundle_files(args.run,stage/"records.zip",coverage)
        files = {p.name:digest(p.read_bytes()) for p in sorted(stage.iterdir())}
        (stage/"checksums.json").write_bytes(encode({"schema_version":1,"files":files}))
        for name in (*files,"checksums.json"):
            os.replace(stage/name,args.out/name)
    summary = coverage["overall"]
    print(f"{summary['admitted']}/{summary['planned']} admitted; {summary['issued']} native attempts; "
          f"{len(queue)} unresolved source entries")


if __name__ == "__main__":
    main()

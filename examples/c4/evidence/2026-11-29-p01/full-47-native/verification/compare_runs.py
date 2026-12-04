"""Compare the original bytes of two November 29 p01 exports. Python standard library."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import gzip
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile


BASELINE = "6548c20776e1b6eb3178963fa5bb148f1ae13cbbe6af7b2c58b9baf53bc3e8b7"
EXPORT_FILES = {"results.json", "records.zip", "coverage.json", "redo.json", "morning.md"}
MISSING = object()
CONTEXT = ("row", "source_row", "checkpoint", "canonical_sha256", "study", "experiment",
           "target", "clue", "rule", "letters_retained", "disclosure")
DESIGN_KEYS = {"row", "study", "experiment", "checkpoint", "canonical_sha256", "served",
               "served_digest", "bank", "target", "rule", "letters_retained", "disclosure",
               "clue", "view_key", "request_sha256", "design_request_sha256"}
LEDGER_KEYS = {"source_row", "attempt", "reused", "provenance", "status", "reason"}


class Number(str):
    """Retain the on-disk JSON token, including sign and exponent, during diagnosis."""


def unique_map(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Duplicate key in input JSON")
    return result


def reject_constant(value):
    raise ValueError(f"Nonstandard numeric token {value}")


def decode(data, exact=False):
    options = {"parse_int": Number, "parse_float": Number} if exact else {}
    return json.loads(data, object_pairs_hook=unique_map, parse_constant=reject_constant, **options)


def display(value):
    if value is MISSING:
        return {"present": False}
    if isinstance(value, Number):
        return json.loads(value)
    if isinstance(value, list):
        return [display(v) for v in value]
    if isinstance(value, dict):
        return {k: display(v) for k, v in value.items()}
    return value


def differences(old, new, path=()):
    """All differing leaves, member-order edits and array additions/removals."""
    if type(old) is not type(new):
        yield path, old, new
    elif isinstance(old, dict):
        if old.keys() == new.keys() and list(old) != list(new):
            yield path + ("<object-key-order>",), list(old), list(new)
        for key in [*old, *(k for k in new if k not in old)]:
            yield from differences(old.get(key, MISSING), new.get(key, MISSING), path + (key,))
    elif isinstance(old, list):
        for i in range(max(len(old), len(new))):
            yield from differences(old[i] if i < len(old) else MISSING,
                                   new[i] if i < len(new) else MISSING, path + (i,))
    elif old != new:
        yield path, old, new


def entry(path, old, new):
    pointer = "/" + "/".join(str(x).replace("~", "~0").replace("/", "~1") for x in path)
    value = {"path": pointer, "old": display(old), "new": display(new)}
    if isinstance(old, Number) or isinstance(new, Number):
        value["old_number_token"] = str(old) if isinstance(old, Number) else None
        value["new_number_token"] = str(new) if isinstance(new, Number) else None
    return value


def put(stream, value):
    stream.write(json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n")


def evidence(folder):
    manifest = decode((folder / "checksums.json").read_bytes())
    indexed = manifest["files"]
    if set(indexed) != EXPORT_FILES:
        raise ValueError(f"Unexpected checksum index in {folder}")
    hashes = {name: sha256((folder / name).read_bytes()).hexdigest() for name in sorted(EXPORT_FILES)}
    if hashes != indexed:
        raise ValueError(f"Export checksum mismatch in {folder}")
    hashes["checksums.json"] = sha256((folder / "checksums.json").read_bytes()).hexdigest()
    raw = (folder / "results.json").read_bytes()
    coverage = decode((folder / "coverage.json").read_bytes())
    return raw, hashes, coverage


def context(row):
    return {k: display(row[k]) for k in CONTEXT if k in row}


def indexed_rows(rows):
    lookup = {int(r["row"]): r for r in rows}
    if len(lookup) != len(rows):
        raise ValueError("Ambiguous logical row ID")
    return lookup


def compare_science(old, new, raw_equal, out_dir):
    old_rows, new_rows = indexed_rows(old["outcomes"]), indexed_rows(new["outcomes"])
    old_order, new_order = list(old_rows), list(new_rows)
    counts = Counter()
    source_ids, choice_ids, vector_ids = set(), set(), set()
    new_positions = {row: i for i, row in enumerate(new_order)}
    old_positions = {row: i for i, row in enumerate(old_order)}
    gaps, sorts, design_changes, row_ids = [], [], [], []
    first_row = first_vector = first_nonrow = None
    per_checkpoint, per_study = Counter(), Counter()
    diff_path = out_dir / "results-differences.jsonl.gz"
    with gzip.open(diff_path, "wt", encoding="utf-8", newline="\n") as stream:
        for number in sorted(old_rows.keys() | new_rows.keys()):
            lhs, rhs = old_rows.get(number), new_rows.get(number)
            base = rhs if rhs is not None else lhs
            pos = new_positions.get(number, old_positions.get(number))
            root_path = ("outcomes", pos)
            changes, kinds = 0, set()
            def record(item):
                nonlocal changes, first_row
                changes += 1
                item["context"] = context(base)
                if lhs and rhs and any(lhs.get(k, MISSING) != rhs.get(k, MISSING) for k in CONTEXT):
                    item["old_context"] = context(lhs)
                if first_row is None:
                    first_row = item
                put(stream, item)
            if lhs is None or rhs is None:
                gaps.append(number)
                record(entry(root_path, lhs if lhs is not None else MISSING, rhs if rhs is not None else MISSING))
                kinds.add("row_presence")
            else:
                if old_positions[number] != pos:
                    sorts.append(number)
                    record(entry(root_path + ("<outcomes-list-index>",), old_positions[number], pos))
                    kinds.add("row_order")
                for path, old_val, new_val in (() if raw_equal else differences(lhs, rhs)):
                    item = entry(root_path + path, old_val, new_val)
                    field = path[0] if path else "<entire-row>"
                    if field in DESIGN_KEYS:
                        kinds.add("design_or_binding")
                    elif field in LEDGER_KEYS:
                        kinds.add("attempt_metadata")
                    elif field == "<object-key-order>":
                        kinds.add("member_order")
                    else:
                        kinds.add("scientific_values")
                    if field == "guess":
                        kinds.add("native_choice")
                        if base.get("source_row") is not None:
                            choice_ids.add(int(base["source_row"]))
                    if field == "probabilities":
                        kinds.add("native_vector")
                        if base.get("source_row") is not None:
                            vector_ids.add(int(base["source_row"]))
                        if len(path) == 2 and isinstance(path[1], int):
                            i = path[1]
                            for side, doc, row in (("old", old, lhs), ("new", new, rhs)):
                                bank = doc["menus"].get(row["bank"], [])
                                item[f"{side}_menu_word"] = bank[i] if i < len(bank) else None
                        item["context"] = context(base)
                        if first_vector is None:
                            first_vector = item
                    record(item)
            if changes:
                row_ids.append(number)
                if base.get("source_row") is not None:
                    source_ids.add(int(base["source_row"]))
                if "design_or_binding" in kinds:
                    design_changes.append(number)
                counts.update(kinds)
                per_study[base["study"]] += 1
                per_checkpoint[base["checkpoint"]] += 1
        nonrow = Counter()
        for top in dict.fromkeys([*old, *new]):
            if top == "outcomes" or raw_equal:
                continue
            for path, left_val, right_val in differences(old.get(top, MISSING), new.get(top, MISSING), (top,)):
                item = entry(path, left_val, right_val)
                nonrow[top] += 1
                if first_nonrow is None:
                    first_nonrow = item
                put(stream, item)
        top_member_order_changed = list(old) != list(new)
        if top_member_order_changed:
            item = entry(("<object-key-order>",), list(old), list(new))
            put(stream, item)
            first_nonrow = first_nonrow or item
    changed_vectors = int(counts["native_vector"])
    return {
        "old_logical_rows": len(old_rows), "new_logical_rows": len(new_rows),
        "same_ordered_row_ids": old_order == new_order, "unaligned_row_ids": gaps,
        "row_ids_with_position_changes": sorts, "design_or_binding_changed_row_ids": design_changes,
        "affected_logical_rows": len(row_ids), "affected_logical_row_ids": row_ids,
        "affected_unique_source_rows": len(source_ids), "changed_choice_rows": int(counts["native_choice"]),
        "changed_choice_sources": len(choice_ids), "changed_vector_rows": changed_vectors,
        "changed_vector_sources": len(vector_ids), "row_counts_by_difference_kind": dict(counts),
        "by_checkpoint": dict(per_checkpoint), "by_study": dict(per_study),
        "first_differing_outcome_field": first_row, "first_differing_vector_element": first_vector,
        "other_sections_differing_leaf_counts": dict(nonrow), "first_non_outcome_difference": first_nonrow,
        "top_level_member_order_changed": top_member_order_changed,
        "byte_difference_without_parsed_field_changes": not raw_equal and not (row_ids or nonrow or top_member_order_changed),
        "all_differences": diff_path.name,
    }


def compact_coverage(cov):
    fields = ("planned", "admitted", "issued", "admitted_sources", "reused", "retries", "failed", "blocked",
              "unknown", "pending", "correct", "distinct_admitted_checkpoint_digests")
    pick = lambda row: {k: row[k] for k in fields}
    return {"overall": pick(cov["overall"]), "studies": {str(s["study"]): pick(s) for s in cov["studies"]},
            "separate_startup": cov.get("separate_startup"),
            "closed_blocks": sum(bool(b["closed"]) for b in cov["blocks"]),
            "failure_rows": len(cov["failures"])}


def native_receipts(old_dir, new_dir, old_cov, new_cov, out_dir):
    def issued_map(cov):
        return {(a["source_row"], a["attempt"]): a for a in cov["attempts"] if a["issued"]}
    lhs, rhs = issued_map(old_cov), issued_map(new_cov)
    common = sorted(lhs.keys() & rhs.keys())
    changes, changed_settings, token_totals = Counter(), [], [Counter(), Counter()]
    first = {}
    with ZipFile(old_dir / "records.zip") as old, ZipFile(new_dir / "records.zip") as new, \
            gzip.open(out_dir / "native-differences.jsonl.gz", "wt", encoding="utf-8", newline="\n") as stream:
        settings = lambda z: {f for f in z.namelist() if f.startswith("blocks/") and f.endswith("/settings.json")}
        old_settings, new_settings = settings(old), settings(new)
        for name in sorted(old_settings | new_settings):
            if name not in old_settings or name not in new_settings or old.read(name) != new.read(name):
                changed_settings.append(name)
        for key in common:
            paths = [f"{a[key]['path']}/" for a in (lhs, rhs)]
            values = {"source_row": key[0], "attempt": key[1]}
            def diff(kind, left, right):
                changes[kind] += 1
                row = dict(values, kind=kind, old=left, new=right)
                first.setdefault(kind, row)
                put(stream,row)
            request_bytes = [z.read(p+"request.json") for z,p in ((old, paths[0]), (new, paths[1]))]
            if request_bytes[0] != request_bytes[1]:
                diff("request_body_bytes", *[sha256(b).hexdigest() for b in request_bytes])
            http = []
            for z, p in ((old, paths[0]), (new, paths[1])):
                try:
                    http.append(decode(z.read(p+"reply.json"))["http"])
                except KeyError:
                    http.append({})
            if http[0].get("status") != http[1].get("status"):
                diff("http_status", *[h.get("status") for h in http])
            payload = [h.get("response") for h in http]
            if payload[0] != payload[1]:
                diff("raw_http_response_payload", *[sha256(s.encode()).hexdigest() if isinstance(s,str) else None for s in payload])
            envelopes = []
            for i, s in enumerate(payload):
                try:
                    answer = decode(s) if isinstance(s,str) else {}
                except (ValueError, TypeError):
                    answer = {}
                envelope = answer if isinstance(answer,dict) else {}
                envelopes.append(envelope)
                usage = envelope.get("usage")
                if isinstance(usage,dict):
                    for k,v in usage.items():
                        if type(v) is int:
                            token_totals[i][k] += v
            for kind, data in (("reported_confidence", [e.get("answers",{}).get("decision",{}).get("confidence") for e in envelopes]),
                               ("reported_usage", [e.get("usage") for e in envelopes])):
                if data[0] != data[1]:
                    diff(kind,*data)
    first_new = min((datetime.fromisoformat(a["issued_utc"]) for a in rhs.values() if a.get("issued_utc")), default=None)
    last_old = max((datetime.fromisoformat(a["received_utc"]) for a in lhs.values() if a.get("received_utc")), default=None)
    return {"matched_attempt_ids":len(common), "only_old_attempt_ids":sorted(lhs.keys()-rhs.keys()),
            "only_new_attempt_ids":sorted(rhs.keys()-lhs.keys()), "settings_files_old":len(old_settings),
            "settings_files_new":len(new_settings), "changed_settings_files":changed_settings,
            "different_issuance_timestamps":sum(lhs[k].get("issued_utc")!=rhs[k].get("issued_utc") for k in common),
            "all_new_issue_times_after_original_replies":bool(first_new and last_old and first_new>last_old),
            "earliest_new_issue_utc":first_new.isoformat() if first_new else None,
            "last_baseline_reply_utc":last_old.isoformat() if last_old else None,
            "old_usage_on_matched_attempts":dict(token_totals[0]),"new_usage_on_matched_attempts":dict(token_totals[1]),
            "changed_native_counts":dict(changes), "first_difference_per_native_field":first,
            "all_native_differences":"native-differences.jsonl.gz"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("old_export","new_export","output"):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    old_dir,new_dir,out = (getattr(args,k).resolve() for k in ("old_export","new_export","output"))
    if old_dir == new_dir or any(out.is_relative_to(p) for p in (old_dir,new_dir)):
        raise ValueError("Use separate inputs and an output outside both export directories")
    left,old_hashes,old_cov = evidence(old_dir)
    right,new_hashes,new_cov = evidence(new_dir)
    if old_hashes["results.json"] != BASELINE:
        raise ValueError("Baseline results do not match the pinned November 29 digest")
    same = left == right
    pos = None if same else next((i for i,(a,b) in enumerate(zip(left,right)) if a!=b), min(len(left),len(right)))
    out.mkdir(parents=True, exist_ok=False)
    old_doc,new_doc = decode(left,exact=True), decode(right,exact=True)
    science=compare_science(old_doc,new_doc,same,out)
    raw=native_receipts(old_dir,new_dir,old_cov,new_cov,out)
    summary = {"direct_results_bytes_equal":same, "old_results_path":str(old_dir/"results.json"),
               "new_results_path":str(new_dir/"results.json"), "old_results_size":len(left), "new_results_size":len(right),
               "old_export_sha256":old_hashes,"new_export_sha256":new_hashes,
               "first_different_byte_offset_zero_based":pos,
               "first_different_bytes_hex":None if pos is None else [b[pos:pos+1].hex() or "EOF" for b in (left,right)],
               "old_coverage":compact_coverage(old_cov),"new_coverage":compact_coverage(new_cov),
               "old_redo_entries":len(decode((old_dir/"redo.json").read_bytes())),
               "new_redo_entries":len(decode((new_dir/"redo.json").read_bytes())),
               "outcome_comparison":science,"native_receipt_comparison":raw}
    (out/"comparison.json").write_bytes((json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode())
    print(json.dumps({"direct_results_bytes_equal":same,"affected_logical_rows":science["affected_logical_rows"],
                      "changed_choices":science["changed_choice_rows"],"changed_vector_sources":science["changed_vector_sources"],
                      "comparison_report":str(out/"comparison.json")}))


if __name__ == "__main__":
    main()

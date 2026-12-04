"""Serial local collector for the frozen p01 Missing Letters schedule."""
import argparse
from collections import Counter
from contextlib import contextmanager
import csv
from datetime import datetime, timezone
from hashlib import sha256
from itertools import groupby
import json
import msvcrt
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import time
from http.client import HTTPException

ROOT = Path(os.environ.get("CINCOG_PANEL_ENGINE", Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(ROOT / "prototypes/framework_lab"))
from framework_lab.ollama_decision import _choice, local_request

DESIGN = ROOT / "docs/research/2026-11-28-missing-letters"
QUAL_HASH = "8be375ff1d1984559669eabd98128ba7b35650dad970bc2e2445cbb6c12bfbbe"
LIMIT = 16_000_000_000
MAX_ATTEMPTS = 3
COOLDOWN_SECONDS = 300
SIX_INSTRUCTION = ("The host selected one word from the offered bank and deleted either its first two, "
                   "middle two, or last two letters. Use the clue and the available rule information "
                   "to recover that word.")
EIGHT_INSTRUCTION = "The host selected one word from the offered bank. Use the clue and the stated rule to recover that word."
LABELS = {
    "delete_first": "Delete first pair (letters retained: 3 through 6)",
    "delete_middle": "Delete middle pair (letters retained: 1, 2, 5, 6)",
    "delete_last": "Delete last pair (letters retained: 1 through 4)",
    "whole": "Whole word (letters retained: 1 through 8)",
    "first": "First four (letters retained: 1 through 4)", "last": "Last four (letters retained: 5 through 8)",
    "odd": "Odd positions (letters retained: 1, 3, 5, 7)",
    "even": "Even positions (letters retained: 2, 4, 6, 8)",
}


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(path.read_bytes())


def wire_bytes(body):
    return json.dumps(body).encode("utf8")


def digest(data):
    return sha256(data).hexdigest()


def persist(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".writing")
    with temporary.open("wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def save(path, value):
    persist(path, json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False).encode("utf8"))


def event(out, kind, **values):
    with (out / "events.jsonl").open("ab") as stream:
        stream.write(wire_bytes({"utc": now(), "kind": kind, **values}) + b"\n")
        stream.flush()
        os.fsync(stream.fileno())


@contextmanager
def exclusive(out):
    lock = out.parent / ".collector.lock"
    with lock.open("a+b") as stream:
        stream.seek(0)
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def request(path, body=None):
    try:
        return local_request(path, body, timeout=600)
    except (OSError, EOFError, HTTPException) as exc:
        return {"status": None, "transport_error": f"{type(exc).__name__}: {exc}"}


def value(receipt):
    if receipt.get("status") != 200 or not isinstance(receipt.get("response"), str):
        raise RuntimeError(str(receipt)[:1200])
    return json.loads(receipt["response"])


def ps():
    return value(request("/api/ps"))


def resident(snapshot, binding):
    models = snapshot["models"]
    if len(models) != 1:
        raise RuntimeError(f"Expected one model resident, found {len(models)}")
    m = models[0]
    if m["name"] != binding["served"] or m["digest"] != binding["served_digest"]:
        raise RuntimeError(f"Unexpected resident {m['name']}")
    if not 0 <= m["size_vram"] <= m["size"] or m["size"] - m["size_vram"] >= LIMIT:
        raise RuntimeError(f"Host allocation violates strict limit: {m['size'] - m['size_vram']} bytes")
    if m["context_length"] != binding["expected_context_length"]:
        raise RuntimeError(f"Unexpected resident context length: {m['context_length']}")
    return m


def prepare(out, qualified):
    manifest_path = out / "manifest.json"
    inputs = out / "inputs"
    if manifest_path.exists():
        m = read(manifest_path)
        for name, expected in m["sha256"].items():
            if digest((inputs / name).read_bytes()) != expected:
                raise ValueError(f"Frozen input changed: {name}")
        if m["runner_sha256"] != digest(Path(__file__).read_bytes()):
            raise ValueError("Collector bytes differ from the original execution")
        return m
    inputs.mkdir(parents=True, exist_ok=True)
    src = {"schedule.csv": DESIGN / "checkpoint-schedule.csv", "panel.json": DESIGN / "panel.json",
           "roster.json": ROOT / "reports/2026-11-28-local-decision-allowlist.json"}
    for name, path in src.items():
        shutil.copyfile(path, inputs / name)
    roster = read(inputs / "roster.json")
    eligible = {c["manifest_sha256"]: c["tag"] for c in roster["checkpoints"]}
    bindings, hashes = {}, {}
    for path in qualified.glob("*.json"):
        raw = path.read_bytes()
        record = json.loads(raw)
        ident = record["identity"]
        key = ident["checkpoint_digest"]
        if key in eligible and record.get("native_receipt", {}).get("status") == 200:
            if ident["checkpoint"] != eligible[key] or key in hashes:
                raise ValueError("Ambiguous qualification record")
            hashes[key] = digest(raw)
            alloc = record["resources"]["after_decision"]["models"]
            model, = alloc
            b = dict(ident, expected_context_length=model["context_length"],
                     prior_host_bytes=model["size"] - model["size_vram"], qualification_sha256=hashes[key])
            resident({"models": alloc}, b)
            bindings[eligible[key]] = b
    aggregate = digest("".join(f"{k} {hashes[k]}\n" for k in sorted(hashes)).encode("ascii"))
    if set(hashes) != set(eligible) or aggregate != QUAL_HASH or len(eligible) != 47:
        raise ValueError("Qualification source identity differs")
    save(inputs / "bindings.json", bindings)
    shutil.copyfile(Path(__file__), inputs / "run_panel.py")
    native_adapter = ROOT / "prototypes/framework_lab/framework_lab/ollama_decision.py"
    m = {"execution": out.name, "protocol": "p01", "started_utc": now(), "qualification_sha256": aggregate,
         "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
         "runner_sha256": digest(Path(__file__).read_bytes()), "native_adapter_sha256": digest(native_adapter.read_bytes()),
         "ollama_version": value(request("/api/version"))["version"], "host_spill_strictly_below": LIMIT,
         "selection": "native validated argmax", "selection_seed": None, "schedule_seed": None,
         "cold_start": "First scheduled native decision with pinned prior solo allocation and continuous polling during cold load; verify current allocation before admission.",
         "retries_after_failure": 2, "planned_conditions": 1739,
         "effect_interpretation": "Descriptive recorded-precision deltas; no new per-checkpoint repeatability calibration.",
         "sha256": {p.name: digest(p.read_bytes()) for p in sorted(inputs.iterdir()) if p.is_file()}}
    save(manifest_path, m)
    return m


def render(row, menus, served):
    six = row["bank"] == "six32"
    rule = "Active deletion rule hidden" if row["active_rule_disclosure"] == "hidden" else LABELS[row["host_rule"]]
    return {"model": served,
            "state": {"role": "C", "observation": {"fragment": row["clue"], "delivery_rule": rule},
                      "objective": {"metric": "exact_recovery", "direction": "maximize", "horizon": 1}},
            "questions": {"decision": {"type": "choice", "instructions": SIX_INSTRUCTION if six else EIGHT_INSTRUCTION,
                                       "criteria": dict.fromkeys(menus[row["bank"]])}}}


def admit(body, http):
    if http.get("status") != 200 or not isinstance(http.get("response"), str):
        raise ValueError(f"HTTP {http.get('status')}: {str(http.get('response', http.get('transport_error')))[:900]}")
    _, answer = _choice(http["response"], body["questions"]["decision"]["criteria"], body["model"])
    return answer["choice"], answer["probabilities"]


def outcome(row, status, source, req_hash=None, key=None, attempt=None, guess=None, reason=None):
    return {"row": int(row["row"]), "status": status, "source_row": source,
            "request_sha256": req_hash, "view_key": key, "attempt": attempt, "guess": guess, "reason": reason}


def rowfile(out, idx):
    return out / "rows" / f"{int(idx):04d}.json"


def native_request(body, cold, binding, folder):
    if not cold:
        return request("/v1/systemone", body), None
    halt = threading.Event()
    samples, violations = [], []

    def observe():
        previous = None
        while not halt.wait(.4):
            try:
                snap = ps()
                state = [(m["name"], m["digest"], m["size"], m["size_vram"], m["context_length"]) for m in snap["models"]]
                if previous != state:
                    samples.append({"utc": now(), "snapshot": snap})
                    previous = state
                if state:
                    resident(snap, binding)
            except Exception as exc:
                violations.append(str(exc))
                return

    observer = threading.Thread(target=observe, daemon=True)
    observer.start()
    try:
        http = request("/v1/systemone", body)
    finally:
        halt.set()
        observer.join()
        save(folder / "cold-residency.json", {"samples": samples, "violations": violations})
    return http, violations[0] if violations else None


def gpu_fault(http):
    """Look for accelerator errors in the full failed response, before display truncation."""
    message = str(http.get("response") or http.get("transport_error") or "")
    if http.get("status") == 200:
        try:
            parsed = json.loads(message)
        except ValueError:
            return False
        message = str(parsed.get("error", "")) if isinstance(parsed, dict) else ""
    message = message.casefold()
    return bool(re.search(r"\b(?:gpu|cuda|hip|vulkan)\b[^\n]{0,60}\b(?:fault|failed|failure|crash|lost|hung|error|out of memory)\b", message)) or any(marker in message for marker in (
        "cuda error", "cuda out of memory", "cuda_error", "cudaerror", "cudamalloc",
        "cublas_status", "ggml_cuda", "device-side assert", "device lost",
        "gpu has fallen off", "gpu fault", "gpu hang", "device removed",
        "hip error", "vk_error_device_lost"))


class CooldownInterrupted(Exception):
    """Stop dispatch if an idle interval cannot be verified."""


def cooldown(out, token, *, reason, binding=None, lease=None, **details):
    folder = out / "cooldowns" / token
    folder.mkdir(parents=True, exist_ok=True)
    completed = folder / "completed.json"
    if completed.exists():
        return
    try:
        if lease and lease["owned"]:
            release(out, folder, binding, lease)
            lease.update(owned=False, last=None)
        if ps()["models"]:
            raise RuntimeError("Cannot start cooldown with a resident model")
    except (RuntimeError, OSError, ValueError) as exc:
        event(out, "cooldown_interrupted", token=token, detail=str(exc))
        raise CooldownInterrupted(str(exc)) from exc
    fields = dict(token=token, reason=reason, required_seconds=COOLDOWN_SECONDS, **details)
    event(out, "cooldown_start", **fields, resident_models=0)
    save(out / "status.json", dict(status="cooldown", utc=now(), **fields))
    started = time.monotonic()
    while (remaining := COOLDOWN_SECONDS - (time.monotonic() - started)) > 0:
        time.sleep(min(15, remaining))
        try:
            if ps()["models"]:
                raise RuntimeError("Unexpected resident model during cooldown")
        except (RuntimeError, OSError, ValueError) as exc:
            event(out, "cooldown_interrupted", token=token, detail=str(exc))
            raise CooldownInterrupted(str(exc)) from exc
    elapsed = time.monotonic() - started
    event(out, "cooldown_end", **fields, elapsed_seconds=elapsed, resident_models=0)
    save(completed, dict(utc=now(), elapsed_seconds=elapsed, **fields))


def issue(out, row, body, binding, key, lease):
    number = int(row["row"])
    raw = wire_bytes(body)
    rh = digest(raw)
    for i in range(1, MAX_ATTEMPTS + 1):
        folder = out / "attempts" / f"{number:04d}" / f"{i:02d}"
        verdict = folder / "verdict.json"
        if verdict.exists():
            result = read(verdict)
            if result["status"] == "failed" and i < MAX_ATTEMPTS:
                continue
            return result
        issued, replied = folder / "issued.json", folder / "reply.json"
        if issued.exists() and (folder / "request.json").read_bytes() != raw:
            raise ValueError("Resumed request bytes differ")
        if not issued.exists():
            if i > 1:
                previous = folder.parent / f"{i - 1:02d}"
                if (previous / "request.json").read_bytes() != raw:
                    raise ValueError("Retry request bytes differ")
                if gpu_fault(read(previous / "reply.json")["http"]):
                    cooldown(out, f"gpu-{number:04d}-{i-1:02d}", reason="gpu_fault",
                             binding=binding, lease=lease, checkpoint=row["checkpoint"],
                             study=row["experiment"], row=number, failed_attempt=i-1,
                             next_attempt=i, request_sha256=rh)
                    save(out / "status.json", dict(status="retrying", utc=now(),
                         study=row["experiment"], checkpoint=row["checkpoint"], row=number, attempt=i))
                else:
                    time.sleep(i - 1)
            before = ps()
            cold = not before["models"]
            if not cold:
                if not lease["owned"]:
                    raise RuntimeError("Another lease appeared before native request")
                lease["last"] = resident(before, binding)
            save(folder / "before.json", before)
            persist(folder / "request.json", raw)
            start = now()
            save(issued, {"issued_utc": start, "view_key": key, "request_sha256": rh})
            http, _ = native_request(body, cold, binding, folder)
            save(replied, {"issued_utc": start, "received_utc": now(), "http": http})
            after = ps()
            save(folder / "after.json", after)
            lease["last"] = after["models"][0] if len(after["models"]) == 1 else None
            if cold and lease["last"] and lease["last"]["digest"] == binding["served_digest"] and lease["last"]["name"] == binding["served"]:
                lease["owned"] = True
        if not replied.exists():
            result = outcome(row, "unknown", number, rh, key, i, reason="Issued before interruption, missing durable reply")
        elif not (folder / "after.json").exists():
            result = outcome(row, "unknown", number, rh, key, i, reason="Reply preserved, contemporaneous residency unknown")
        else:
            http = read(replied)["http"]
            after = read(folder / "after.json")
            try:
                cold_record = folder / "cold-residency.json"
                if cold_record.exists() and read(cold_record)["violations"]:
                    raise RuntimeError(read(cold_record)["violations"][0])
                if after["models"] or http.get("status") == 200:
                    resident(after, binding)
            except (ValueError, KeyError, RuntimeError) as exc:
                result = outcome(row, "blocked", number, rh, key, i, reason=str(exc))
            else:
                try:
                    guess, _ = admit(body, http)
                    result = outcome(row, "admitted", number, rh, key, i, guess=guess)
                except (TypeError, ValueError, KeyError, RecursionError) as exc:
                    result = outcome(row, "failed", number, rh, key, i, reason=str(exc))
        save(verdict, result)
        if result["status"] != "admitted":
            event(out, "decision_attempt_failure", checkpoint=row["checkpoint"], experiment=row["experiment"],
                  gpu_fault=replied.is_file() and gpu_fault(read(replied)["http"]), **result)
        if result["status"] != "failed" or i == MAX_ATTEMPTS:
            return result


def release(out, block, binding, lease):
    for i in range(1, MAX_ATTEMPTS + 1):
        snapshot = ps()
        if not snapshot["models"]:
            save(block / "released.json", snapshot)
            return
        m = lease["last"]
        if (not lease["owned"] or not m or len(snapshot["models"]) != 1 or m["name"] != binding["served"]
                or m["digest"] != binding["served_digest"] or snapshot["models"][0] != m):
            raise RuntimeError("Cannot release a changed or unowned lease")
        receipt = request("/api/generate", {"model": binding["served"], "keep_alive": 0, "stream": False})
        save(block / f"unload-{i}.json", receipt)
        for _ in range(40):
            snap = ps()
            if not snap["models"]:
                save(block / "released.json", snap)
                return
            time.sleep(.25)
        event(out, "unload_failure", block=block.name, attempt=i, receipt=receipt)
    raise RuntimeError("Release was not verified after three attempts")


def run_block(out, rows, menus, binding, version):
    first = rows[0]
    tag = first["checkpoint"]
    name = first["experiment"].split("-")[0] + "-" + f"{int(first['roster_position']):02d}"
    block = out / "blocks" / name
    if all(rowfile(out, r["row"]).exists() for r in rows) and (block / "done.json").exists():
        return
    block.mkdir(parents=True, exist_ok=True)
    lease = {"owned": False, "last": None}
    try:
        if value(request("/api/version"))["version"] != version or binding["ollama_version"] != version:
            raise RuntimeError("Ollama version changed")
        tags = {m["name"]: m["digest"] for m in value(request("/api/tags"))["models"]}
        if tags.get(tag) != binding["checkpoint_digest"] or tags.get(binding["served"]) != binding["served_digest"]:
            raise RuntimeError("Installed binding differs from frozen digests")
        show = value(request("/api/show", {"model": binding["served"]}))
        settings = {"parameters": show.get("parameters"), "capabilities": show.get("capabilities"),
                    "context": binding["expected_context_length"], "version": version,
                    "canonical": binding["checkpoint_digest"], "served": binding["served_digest"],
                    "selection": "argmax", "adapter": digest((ROOT / "prototypes/framework_lab/framework_lab/ollama_decision.py").read_bytes())}
        save(block / "settings.json", settings)
        before = ps()
        save(block / "entry-residency.json", before)
        if before["models"]:
            raise RuntimeError("Another lease was resident on block entry")
        for row in rows:
            dest = rowfile(out, row["row"])
            if dest.exists():
                continue
            body = render(row, menus, binding["served"])
            raw = wire_bytes(body)
            key = digest(wire_bytes(settings) + b"\0" + raw)
            earlier = row["earlier_row_with_same_design_view"]
            prior = read(rowfile(out, earlier)) if earlier and rowfile(out, earlier).exists() else None
            if prior and prior["view_key"] == key and prior["request_sha256"] == digest(raw):
                result = dict(prior, row=int(row["row"]))
            else:
                result = issue(out, row, body, binding, key, lease)
            save(dest, result)
            if result["status"] == "blocked" and result["source_row"] == int(row["row"]):
                raise RuntimeError(result["reason"])
    except (ValueError, OSError, RuntimeError, KeyError) as exc:
        event(out, "block_failure", checkpoint=tag, block=name, reason=str(exc))
        for row in rows:
            if not rowfile(out, row["row"]).exists():
                i = int(row["row"])
                attempts = out / "attempts" / f"{i:04d}"
                if attempts.exists() and list(attempts.glob("*/issued.json")):
                    a = max(int(p.parent.name) for p in attempts.glob("*/issued.json"))
                    result = outcome(row, "unknown", i, attempt=a, reason=str(exc))
                else:
                    result = outcome(row, "blocked", i, reason=str(exc))
                save(rowfile(out, i), result)
    finally:
        if lease["owned"]:
            release(out, block, binding, lease)
    counts = Counter(read(rowfile(out, r["row"]))["status"] for r in rows)
    save(block / "done.json", {"checkpoint": tag, "utc": now(), "counts": counts})
    print(now(), name, tag, dict(counts), flush=True)


def collect(out, qualified):
    out.mkdir(parents=True, exist_ok=True)
    with exclusive(out):
        manifest = prepare(out, qualified)
        with (out / "inputs/schedule.csv").open(encoding="utf8", newline="") as stream:
            schedule = list(csv.DictReader(stream))
        menus = read(out / "inputs/panel.json")["menus_in_display_order"]
        bindings = read(out / "inputs/bindings.json")
        if len(schedule) != 1739:
            raise RuntimeError("Incomplete schedule")
        import wandb
        with wandb.init(project="cincog", id=manifest["execution"], name=manifest["execution"],
                        job_type="full-panel", config={"roster_sha256":manifest["sha256"]["roster.json"]},
                        mode="offline", dir=str(out)) as wb:
            previous_study = None
            for study, study_rows in groupby(schedule, lambda r: r["experiment"]):
                rows = list(study_rows)
                summary = out / "studies" / study / "summary.json"
                if summary.exists():
                    previous_study = study
                    continue
                if previous_study is not None:
                    cooldown(out, "before-" + study, reason="study_transition",
                             from_study=previous_study, to_study=study)
                summary.parent.mkdir(parents=True, exist_ok=True)
                for tag, group in groupby(rows, lambda r: r["checkpoint"]):
                    group = list(group)
                    save(out / "status.json", {"study": study, "checkpoint": tag, "roster_position": group[0]["roster_position"], "utc": now()})
                    run_block(out, group, menus, bindings[tag], manifest["ollama_version"])
                results = [read(rowfile(out, r["row"])) for r in rows]
                metrics = dict(Counter(r["status"] for r in results), scheduled=len(rows),
                               correct=sum(x["guess"] == r["host_target"] for x, r in zip(results, rows) if x["status"] == "admitted"))
                wb.log(dict(study=study, **metrics))
                save(summary, metrics)
                previous_study = study
        save(out / "status.json", {"status": "collection complete", "utc": now()})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--qualified", type=Path, default=Path("C:/Users/rudig/Documents/py/cincog/.cache/c4-residency-n28/records"))
    args = cli.parse_args()
    collect(args.output.resolve(), args.qualified)

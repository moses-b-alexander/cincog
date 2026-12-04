"""Break down observed request windows for the completed p01 Missing Letters run."""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from statistics import median
from zipfile import ZipFile

VERIFIED_RECORDS_SHA256 = {
    "aabb94a99dbd3f8f37a682f1dd4337b5ff714ff91868de9fdbad7c8806a9b47d",  # Original C: collection
    "cbcec57239242f0e8f064cc722a284204ce68ae33f287bceef6665abf1f49049",  # D: collection
}
MICROSECOND = timedelta(microseconds=1)
STUDIES = ("Six-letter deletion", "Eight-letter halves", "Eight-letter alternating")


def seconds(micros, places=6):
    return f"{micros / 1_000_000:.{places}f}"


def write_csv(path, records):
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def read_windows(archive):
    def get(name):
        return json.loads(archive.read(name))

    schedule = list(csv.DictReader(StringIO(archive.read("inputs/schedule.csv").decode())))
    sources, records, blocks = {}, [], {}
    issued_count = sum(name.endswith("/issued.json") for name in archive.namelist())
    last_receipt = None
    for row in schedule:
        row_id = int(row["row"])
        outcome = get(f"rows/{row_id:04}.json")
        source_row = outcome["source_row"]
        if outcome["status"] != "admitted" or outcome["attempt"] != 1:
            raise ValueError(f"Unexpected outcome at row {row_id}")
        study = int(row["experiment"].split("-")[0])
        block = study, int(row["roster_position"])
        if source_row == row_id:
            folder = f"attempts/{row_id:04}/01"
            marker = get(folder + "/issued.json")
            reply = get(folder + "/reply.json")
            before = get(folder + "/before.json")
            start = datetime.fromisoformat(marker["issued_utc"])
            end = datetime.fromisoformat(reply["received_utc"])
            if (reply["issued_utc"] != marker["issued_utc"] or reply["http"]["status"] != 200
                    or end < start or (last_receipt is not None and start < last_receipt)):
                raise ValueError(f"Inconsistent receipt times or status at {folder}")
            cold = before["models"] == []
            if cold != (block not in blocks):
                raise ValueError(f"Unexpected first-request residency at row {row_id}")
            last_receipt = end
            blocks[block] = end
            sources[source_row] = dict(start=marker["issued_utc"], end=reply["received_utc"],
                                       us=(end-start)//MICROSECOND, cold=cold, folder=folder,
                                       key=marker["view_key"])
        source = sources[source_row]
        if outcome["view_key"] != source["key"]:
            raise ValueError(f"Invalid receipt link at row {row_id}")
        records.append(dict(row=row_id, study=study, roster_position=block[1],
                            checkpoint=row["checkpoint"], target=row["host_target"], clue=row["clue"],
                            rule=row["host_rule"], letters_retained=row["letters_retained"],
                            disclosure=row["active_rule_disclosure"], source_row=source_row))
    if (len(records), len(sources), len(blocks), issued_count) != (1739, 1551, 141, 1551):
        raise ValueError("Schedule, sources, blocks or attempt count differs from the complete run")
    for (study, position), end in blocks.items():
        done = get(f"blocks/{study}-{position:02}/done.json")
        if datetime.fromisoformat(done["utc"]) < end:
            raise ValueError("Block closes before its final response")
    return records, sources


def build(archive, output, audit=None):
    archive_sha256 = sha256(archive.read_bytes()).hexdigest()
    if archive_sha256 not in VERIFIED_RECORDS_SHA256:
        raise ValueError("The supplied ZIP differs from the verified p01 evidence archives")
    with ZipFile(archive) as z:
        records, sources = read_windows(z)
        manifest = json.loads(z.read("manifest.json"))
        earlier_startup = json.loads(z.read("startup-context.json")) if "startup-context.json" in z.namelist() else {}
    failed_preloads = sum(n for status, n in earlier_startup.get("load_http_status_counts", {}).items()
                          if not status.startswith("2"))
    preload_note = f" The {failed_preloads} failed load-only operations belong to the earlier startup." if failed_preloads else ""
    counts = Counter(r["source_row"] for r in records)
    if max(counts.values()) != 2:
        raise ValueError("Unexpected reuse multiplicity")
    details, grouped, models = [], defaultdict(list), defaultdict(list)
    for r in records:
        source = sources[r["source_row"]]
        new = r["row"] == r["source_row"]
        uses = counts[r["source_row"]]
        details.append(dict(**r, issued_here=int(new), source_uses=uses,
                            source_start_state="cold" if source["cold"] else "warm",
                            source_issued_utc=source["start"], source_received_utc=source["end"],
                            source_elapsed_s=seconds(source["us"]),
                            new_request_s=seconds(source["us"] if new else 0),
                            equal_share_s=seconds(source["us"]/uses, 7), receipt=source["folder"] + "/reply.json"))
        grouped[r["checkpoint"], r["study"], r["target"]].append(r)
        if new:
            models[r["checkpoint"]].append(source)
    setups = []
    for (tag, study, target), cells in grouped.items():
        fresh = [sources[r["row"]] for r in cells if r["source_row"] == r["row"]]
        span = datetime.fromisoformat(fresh[-1]["end"])-datetime.fromisoformat(fresh[0]["start"])
        setups.append(dict(study=study, checkpoint=tag, target=target,
                           scheduled_conditions=len(cells), new_requests=len(fresh),
                           cold_requests=sum(s["cold"] for s in fresh), reused=len(cells)-len(fresh),
                           new_request_s=seconds(sum(s["us"] for s in fresh)),
                           first_new_issue_to_last_new_reply_s=seconds(span//MICROSECOND),
                           equal_share_s=seconds(sum(sources[r["source_row"]]["us"]/counts[r["source_row"]]
                                                     for r in cells), 7)))
    if len(setups) != 705 or len(models) != 47:
        raise ValueError("Model/setup coverage differs")
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output/"timings-by-condition.csv", details)
    write_csv(output/"timings-by-setup.csv", setups)

    lines = ["# Missing Letters · measured execution times", "",
             "One trial here is one checkpoint on one target in one study, with two or three scheduled conditions. "
             "The 47 checkpoints completed 705 such trials and 1,739 scored conditions. "
             "The tables give the sum of issue-to-receipt seconds for requests first issued in each trial.", "",
             "[Every condition and source timestamp (CSV)](timings-by-condition.csv) · "
             "[Every target setup, including elapsed span (CSV)](timings-by-setup.csv)", "",
             "| Initial residency | New requests | Total seconds | Median seconds | Min–max seconds |",
             "|---|---:|---:|---:|---:|"]
    for cold, label in ((True, "Cold, first scheduled call after release"), (False, "Warm, checkpoint resident")):
        durations = [s["us"] for s in sources.values() if s["cold"] == cold]
        lines.append(f"| {label} | {len(durations):,} | {seconds(sum(durations),3)} | "
                     f"{seconds(median(durations),3)} | {seconds(min(durations),3)}–{seconds(max(durations),3)} |")
    total = sum(s["us"] for s in sources.values())
    lines += ["", f"The 1,551 distinct request windows sum to {total/1e6:,.3f} seconds."]
    if audit:
        a = json.loads(audit.read_bytes())
        if a["run"] != manifest["execution"] or a["started_utc"] != manifest["started_utc"]:
            raise ValueError("Execution audit and ZIP describe different runs")
        wall = (datetime.fromisoformat(a["finished_utc"])-datetime.fromisoformat(a["started_utc"]))//MICROSECOND
        lines[-1] += f" Collection took {wall/1e6:,.3f} seconds end to end. Another {(wall-total)/1e6:,.3f} seconds elapsed outside these windows."
    lines += ["", "The collector timestamped each issue before saving the issuance marker. It timestamped the reply after "
              "the local HTTP request returned. For cold calls this includes loading, joining the residency observer "
              "and writing its observations. The backend supplied token counts and a choice distribution; it supplied "
              "no inference-only or model-load duration. The measured windows exclude subsequent validation, row writes "
              "and checkpoint release." + preload_note, "",
              "A linked score adds zero new request seconds. The condition CSV gives the source interval and receipt path "
              "for each of the 188 links. For an alternative accounting of shared work, the equal-share column divides "
              "a source interval equally across the rows it scored. Both ways of allocating time sum to the same total. "
              "The setup CSV also measures elapsed time from the first new issue to the last new receipt for each setup, "
              "including work between those requests.", "",
              "## Timing by checkpoint and target", "",
              "Each cell is the sum of new request windows in seconds, rounded to the nearest millisecond. "
              "Setup order determines which target pays for cold loading. REPEAL carries the cold hidden REAL request "
              "also used to score REALTY. DISTRESS carries the cold whole word in halves and the cold odd-position "
              "request in alternating. The three shared whole words were issued in halves."]
    for study, label in enumerate(STUDIES, 1):
        groups = [row for row in setups if row["study"] == study]
        targets = list(dict.fromkeys(r["target"] for r in groups))
        lookup = {(r["checkpoint"],r["target"]):r for r in groups}
        lines += ["", f"### {label}", "", "| Checkpoint | "+" | ".join(t.upper() for t in targets)+" |",
                  "|---|"+"---:|"*len(targets)]
        for tag in models:
            cells = [f"{float(lookup[tag,t]['new_request_s']):.3f}" for t in targets]
            lines.append(f"| `{tag}` | "+" | ".join(cells)+" |")
    lines += ["", "## Warm and cold requests per checkpoint", "",
              "Each checkpoint supplied three cold calls and 30 warm calls. Every checkpoint saw the same schedule. "
              "Times reflect this machine, the served checkpoint configuration and these menus.", "",
              "| Checkpoint | Cold median (s) | Warm median (s) | All 33 new requests (s) |",
              "|---|---:|---:|---:|"]
    for tag, group in models.items():
        cold = [s["us"] for s in group if s["cold"]]
        warm = [s["us"] for s in group if not s["cold"]]
        if (len(cold),len(warm)) != (3,30):
            raise ValueError("Unexpected cold/warm split for "+tag)
        lines.append(f"| `{tag}` | {seconds(median(cold),3)} | {seconds(median(warm),3)} | "
                     f"{seconds(sum(cold)+sum(warm),3)} |")
    lines += ["", f"Source SHA-256 of `records.zip` is `{archive_sha256}`."]
    (output/"timings.md").write_bytes(("\n".join(lines)+"\n").encode("utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path, help="Published full-run records.zip")
    parser.add_argument("output", type=Path)
    parser.add_argument("--audit", type=Path, help="Include end-to-end time from execution-audit.json")
    args = parser.parse_args()
    build(args.records, args.output, args.audit)

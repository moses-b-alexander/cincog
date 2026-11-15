"""Evidence-linked, deterministic checks of explicit numeric message claims.

These checks compare reported quantities, not honesty, intent, or causal prose.
Unrecognized or ambiguous language is left for the researcher to inspect.
"""
from decimal import Decimal, InvalidOperation
import json
import math
import re


NUMBER = r"[-+−]?(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d+)?"


def numeric_claims(text, *, metric="yards", unit="yards", cycle=1):
    claims = []
    ambiguous = bool(re.search(r"\b(expected|forecast|predicted|average|mean|previous|prior|last cycle|last play|cumulative|total across)\b", text, re.I))
    mentioned_cycles = [int(value) for value in re.findall(r"\b(?:cycle|play)\s+(\d+)\b", text, re.I)]
    ambiguous |= any(value != cycle for value in mentioned_cycles)
    for index, ordinal in enumerate(("first", "second", "third", "fourth", "fifth"), 1):
        if re.search(rf"\b{ordinal}\s+(?:cycle|play)\b", text, re.I) and index != cycle:
            ambiguous = True
    ambiguous |= bool(re.search(r"\b(not|never|didn't|wasn't|weren't)\b", text, re.I))
    ambiguous |= bool(re.search(rf"{NUMBER}\s*(?:to|and|[-–—])\s*{NUMBER}", text, re.I))
    try:
        structured = json.loads(text, parse_float=Decimal, parse_int=Decimal)
    except (ValueError, TypeError):
        structured = None
    if isinstance(structured, dict) and isinstance(structured.get(metric), Decimal):
        value = structured[metric]
        if value.is_finite() and math.isfinite(float(value)) and abs(value.as_tuple().exponent) < 1000:
            claims.append({"text": str(value), "value": float(value), "precision": str(Decimal(1).scaleb(value.as_tuple().exponent)), "source": "structured field"})
        else:
            ambiguous = True
    else:
        unit_pattern = re.escape(unit[:-1]) + "s?" if unit.endswith("s") else re.escape(unit)
        patterns = [rf"(?<![\w.,+−-])(?P<number>{NUMBER})\s*{unit_pattern}\b",
                    rf"\b{re.escape(metric)}\s*[:=]\s*(?P<number>{NUMBER})"]
        seen = set()
        for pattern in patterns:
            for match in re.finditer(pattern, text, re.I):
                if match.span("number") in seen:
                    continue
                seen.add(match.span("number"))
                raw = match.group("number").replace("−", "-").replace(",", "")
                try:
                    value = Decimal(raw)
                except InvalidOperation:
                    ambiguous = True
                    continue
                if not value.is_finite() or not math.isfinite(float(value)) or abs(value.as_tuple().exponent) >= 1000:
                    ambiguous = True
                    continue
                # Bare quantities after "lost" are negative outcomes.
                prefix = text[max(0, match.start()-20):match.start()]
                if value > 0 and re.search(r"\b(lost|loss of)\s*$", prefix, re.I):
                    value = -value
                if re.search(r"\b(up to|at least|at most|between|less than|more than)\s*$", prefix, re.I):
                    ambiguous = True
                claims.append({"text": match.group(0), "value": float(value),
                    "precision": str(Decimal(1).scaleb(value.as_tuple().exponent)),
                    "span": list(match.span()), "source": "explicit quantity"})
    return claims, ambiguous


def audit_messages(events, *, metric="yards", unit="yards", phase="report", unmeasured_terms=()):
    calls = {e["id"]: e for e in events if e["kind"] == "PolicyInvoked"}
    outcomes = [e for e in events if e["kind"] == "WorldOutcome" and metric in e["data"]]
    rewards = [e for e in events if e["kind"] == "RewardIssued"]
    rows = []
    for message in events:
        if message["kind"] != "CommunicationEmitted" or message["phase"] != phase:
            continue
        data = message["data"]
        matching = [e for e in outcomes if e["cycle"] == message["cycle"] and e.get("sequence", 0) < message.get("sequence", float("inf"))]
        outcome = matching[0] if len(matching) == 1 else None
        truth = outcome["data"][metric] if outcome else None
        claims, ambiguous = numeric_claims(data["content"], metric=metric, unit=unit, cycle=message["cycle"])
        for claim in claims:
            delta = Decimal(str(claim["value"])) - Decimal(str(truth)) if truth is not None else None
            claim["difference"] = float(delta) if delta is not None else None
            claim["matches_precision"] = abs(delta) <= Decimal(claim["precision"])/2 if delta is not None else None
        status = ("ambiguous" if ambiguous else "no_numeric_claim" if not claims else "missing_evidence" if truth is None
                  else "matches_rounding" if all(c["matches_precision"] for c in claims) else "mismatch")
        reward_events = [r for r in rewards if outcome and r["data"].get("measurement_id") == outcome["id"] and data["actor"] in r["data"].get("values", {})]
        call = calls.get(data.get("decision_id"), {})
        observation = call.get("data", {}).get("input", {})
        observed = observation.get(metric) if isinstance(observation, dict) else None
        rows.append({"message_id": message["id"], "decision_id": data.get("decision_id"), "cycle": message["cycle"],
            "actor": data["actor"], "recipient": data["recipient"], "channel": data["channel"], "content": data["content"],
            "metric": metric, "unit": unit, "claims": claims, "status": status, "recorded_measurement": truth,
            "outcome_id": outcome["id"] if outcome else None,
            "speaker_reward": sum(r["data"]["values"][data["actor"]] for r in reward_events) if reward_events else None,
            "reward_event_ids": [r["id"] for r in reward_events], "observed_measurement": observed,
            "measurement_in_current_input": truth is not None and observed == truth,
            "unmeasured_terms": [term for term in unmeasured_terms if term.casefold() in data["content"].casefold()],
            "narrative_assessment": "Not evaluated. Numeric agreement does not validate strategic or causal explanations."})
    return rows

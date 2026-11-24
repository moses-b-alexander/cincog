"""TypeSafe Jev Choice provider for the finite action forms of candidate B."""
from __future__ import annotations

import base64
from http.client import HTTPSConnection, HTTPException
from itertools import product
import json
import math
import os
import random

from .objects import UnsupportedDecision


class UnsupportedChoiceForm(UnsupportedDecision):
    """The workflow offered an open-ended field to a finite-choice participant."""


def _catalog(schema):
    """Expand each form separately so correlated arguments stay together."""
    commands = {}
    for form in schema["anyOf"]:
        properties = form["properties"]
        name = properties["action"]["const"]
        fields = properties["args"]["properties"]
        if any("enum" not in field for field in fields.values()):
            raise UnsupportedChoiceForm("Jev Choice requires a finite enumeration for every argument")
        for values in product(*(field["enum"] for field in fields.values())):
            command = {"action": name, "args": dict(zip(fields, values))}
            commands.setdefault(json.dumps(command, sort_keys=True), command)
    actions = list(commands.values())
    if not actions:
        raise ValueError("Jev Choice requires a nonempty catalog")
    if all(not cmd["args"] for cmd in actions):
        labels = [cmd["action"] for cmd in actions]
    elif len(schema["anyOf"]) == 1 and all(len(cmd["args"]) == 1 for cmd in actions):
        values = [next(iter(cmd["args"].values())) for cmd in actions]
        labels = values if all(type(v) is str and v for v in values) else None
    else:
        labels = None
    if labels is None:
        labels = [f"option_{i}" for i in range(1, len(actions) + 1)]
    return dict(zip(labels, actions))


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate response key")
    return result


def _invalid_number(token):
    raise ValueError(f"invalid JSON number {token}")


def _probability(value):
    return type(value) in (int, float) and 0 <= value <= 1


def _choice(raw, catalog, model):
    envelope = json.loads(raw, object_pairs_hook=_unique, parse_constant=_invalid_number)
    returned_model = envelope["model"]
    if not isinstance(returned_model, str) or not returned_model:
        raise ValueError("missing response model")
    if model not in ("jev-latest", "jev-preview") and returned_model != model:
        raise ValueError("unexpected response model")
    answer = envelope["answers"]["decision"]
    probs = answer["probabilities"]
    if (answer["type"] != "choice" or not isinstance(probs, dict) or probs.keys() != catalog.keys()
            or not all(_probability(p) for p in probs.values())
            or not math.isclose(math.fsum(probs.values()), 1.0, rel_tol=0, abs_tol=1e-6)):
        raise ValueError("invalid choice probability distribution")
    if (answer["choice"] not in probs or probs[answer["choice"]] != max(probs.values())
            or not _probability(answer["confidence"])):
        raise ValueError("invalid reported choice or confidence")
    return returned_model, answer


def _http_transport(key):
    def post(body):
        connection = HTTPSConnection("api.typesafe.ai", timeout=90)
        status = None
        try:
            connection.request("POST", "/v1/systemone", json.dumps(body).encode("utf-8"),
                               {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
            response = connection.getresponse()
            status = response.status
            data = response.read()
            try:
                return {"status": response.status, "response": data.decode("utf-8")}
            except UnicodeDecodeError:
                return {"status": response.status, "response_base64": base64.b64encode(data).decode("ascii")}
        except (OSError, HTTPException) as exc:
            receipt = {"transport_error": type(exc).__name__}
            if status is not None:
                receipt["status"] = status
            return receipt
        finally:
            connection.close()
    return post


class JevChoice:
    """A B provider. An injected transport takes a public body and returns a wire receipt."""

    def __init__(self, model, *, selection="argmax", seed=61101, transport=None):
        if not isinstance(model, str) or not model.strip():
            raise ValueError("supply a Jev model ID")
        if selection not in ("argmax", "sample") or type(seed) is not int:
            raise ValueError("expected argmax or sample selection and an integer seed")
        if transport is None:
            key = os.environ.get("TYPESAFE_API_KEY")
            if not key:
                raise ValueError("set TYPESAFE_API_KEY to use the hosted Jev provider")
            transport = _http_transport(key)
        self.transport = transport
        self.model = model
        self.selection = selection
        self.seed = seed
        self.rng = random.Random(seed)
        self.wire = []

    def identity(self):
        return {"provider": "typesafe_choice", "model": self.model, "selection": self.selection,
                "selection_seed": self.seed if self.selection == "sample" else None}

    def criteria(self, catalog):
        return {k: json.dumps(cmd, separators=(",", ":")) for k, cmd in catalog.items()}

    def __call__(self, request):
        catalog = _catalog(request["schema"])
        body = {"model": self.model,
                "state": {k: request[k] for k in ("role", "observation", "objective")},
                "questions": {"decision": {"type": "choice", "instructions": request["instruction"],
                                          "criteria": self.criteria(catalog)}}}
        receipt = self.transport(body)
        wire = {"body": body, **receipt}
        self.wire.append(wire)
        if "transport_error" in receipt or receipt["status"] != 200:
            raise ConnectionError("Jev request failed; see the transport receipt")
        if "response_base64" in receipt:
            wire["invalid_response"] = "response is not UTF-8"
            return ""
        try:
            model, answer = _choice(receipt["response"], catalog, self.model)
        except (ValueError, TypeError, KeyError, RecursionError) as exc:
            wire["invalid_response"] = str(exc)
            return ""  # Session records an invalid attempt and applies its normal retry policy.
        selected = answer["choice"]
        if self.selection == "sample":
            weights = [answer["probabilities"][label] for label in catalog]
            selected = self.rng.choices(list(catalog), weights=weights, k=1)[0]
        wire.update(resolved_model=model, reported_choice=answer["choice"], selected_option=selected,
                    probabilities=answer["probabilities"], confidence=answer["confidence"])
        return json.dumps(catalog[selected], separators=(",", ":"))


def replay(binding, wires, run):
    """Recreate a trace from raw Jev replies with no credentials or model calls."""
    rows = iter(wires)
    mismatch = False

    def transport(body):
        nonlocal mismatch
        row = next(rows, None)
        # Order is an experimental input, including the order of the choice criteria.
        if row is None or json.dumps(body) != json.dumps(row["body"]):
            mismatch = True
            raise ValueError("Jev request differs from saved wire body")
        if "transport_error" in row:
            return {k: row[k] for k in ("transport_error", "status") if k in row}
        if "response_base64" in row:
            data = base64.b64decode(row["response_base64"], validate=True)
            try:
                raw = data.decode("utf-8")
            except UnicodeDecodeError:
                return {"status": row["status"], "response_base64": row["response_base64"]}
            return {"status": row["status"], "response": raw}
        return {"status": row["status"], "response": row["response"]}

    adapter = JevChoice
    if binding["provider"] == "local_ollama_systemone":
        from .ollama_decision import OllamaDecision
        adapter = OllamaDecision
    provider = adapter(binding["model"], selection=binding["selection"],
                         seed=binding["selection_seed"] if binding["selection"] == "sample" else 0,
                         transport=transport)
    if binding != provider.identity():
        raise ValueError("invalid Jev binding")
    result = run(provider)
    if (mismatch or next(rows, None) is not None
            or json.dumps(provider.wire, sort_keys=True) != json.dumps(wires, sort_keys=True)):
        raise ValueError("Jev replay differs from transport evidence")
    return result

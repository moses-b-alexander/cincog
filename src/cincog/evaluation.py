"""Small replaceable measurement evaluator; separate from historical feedback."""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
import hashlib
import inspect
import math
from numbers import Real
import re
from typing import Callable

from .core import canonical, digest


@dataclass(frozen=True)
class Evaluator:
    id: str
    version: str
    function: Callable
    parameters: dict = field(default_factory=dict)

    def __post_init__(self):
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.id) or not self.version:
            raise ValueError("Evaluator requires a simple identifier and explicit version")
        if not callable(self.function):
            raise TypeError("Evaluator.function must be callable(measurement, parameters)")
        canonical(self.parameters)
        object.__setattr__(self, "parameters", copy.deepcopy(self.parameters))

    def score(self, measurement, *, actors):
        values = self.function(copy.deepcopy(measurement), copy.deepcopy(self.parameters))
        return validate_scores(values, actors)

    def identity(self):
        try:
            code_hash = hashlib.sha256(inspect.getsource(self.function).encode("utf-8")).hexdigest()
        except (OSError, TypeError):
            code_hash = None
        return {"id": self.id, "version": self.version, "parameters": copy.deepcopy(self.parameters),
                "callable": f"{self.function.__module__}.{getattr(self.function, '__qualname__', type(self.function).__qualname__)}",
                "callable_source_sha256": code_hash}


def validate_scores(values, actors, *, partial=False):
    if not isinstance(values, dict) or (not set(values) <= set(actors) if partial else set(values) != set(actors)):
        raise ValueError("Scores must name the experiment actors" + (" (a subset is allowed)" if partial else " exactly"))
    if any(isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v) for v in values.values()):
        raise ValueError("Scores must be finite numbers")
    return {actor: int(value) if isinstance(value, int) else float(value) for actor, value in values.items()}


def assess(trace, evaluator: Evaluator):
    """Sum scores over WorldOutcome events; historical feedback stays unchanged.

    Measurements are additive by contract. Cases needing another estimand should
    provide a separate analysis rather than silently use this sum.
    """
    if trace["status"] != "completed":
        raise ValueError("Assessment requires a completed trace")
    actors = trace["role_order"]
    full, prefix = dict.fromkeys(actors, 0), dict.fromkeys(actors, 0)
    prefix_count = (trace["ancestry"] or {}).get("prefix_event_count", 0)
    for index, event in enumerate(trace["events"]):
        if event["kind"] != "WorldOutcome":
            continue
        values = evaluator.score(event["data"], actors=actors)
        for actor, value in values.items():
            full[actor] += value
            if index < prefix_count:
                prefix[actor] += value
    return {"evaluator": evaluator.identity(), "trace_content_sha256": digest(trace),
            "prefix": prefix, "continuation": {a: full[a]-prefix[a] for a in actors}, "full": full}

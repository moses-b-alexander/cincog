"""Explicit end-of-cycle stopping rules, evaluated against recorded measurements."""
from dataclasses import asdict, dataclass
import math


@dataclass(frozen=True)
class TerminalCondition:
    kind: str
    count: int | None = None
    metric: str | None = None
    window: int | None = None
    threshold: float | None = None

    def __post_init__(self):
        if self.kind == "cycle_count":
            if type(self.count) is not int or self.count < 1:
                raise ValueError("Terminal cycle count must be a positive integer")
            if any(v is not None for v in (self.metric, self.window, self.threshold)):
                raise ValueError("cycle_count accepts only count")
        elif self.kind == "rolling_sum_below":
            if not isinstance(self.metric, str) or not self.metric.strip():
                raise ValueError("Terminal metric must be a nonempty field name")
            if type(self.window) is not int or self.window < 1:
                raise ValueError("Terminal window must be a positive integer")
            if type(self.threshold) not in (int, float) or not math.isfinite(self.threshold):
                raise ValueError("Terminal threshold must be finite")
            if self.count is not None:
                raise ValueError("rolling_sum_below has no cycle cap")
        elif self.kind == "never":
            if any(v is not None for v in (self.count, self.metric, self.window, self.threshold)):
                raise ValueError("never accepts no parameters")
        else:
            raise ValueError("Unknown terminal condition")

    @classmethod
    def after_cycles(cls, count):
        return cls("cycle_count", count=count)

    @classmethod
    def rolling_sum_below(cls, metric, *, window, threshold):
        return cls("rolling_sum_below", metric=metric, window=window, threshold=threshold)

    @classmethod
    def never(cls):
        return cls("never")

    def to_dict(self):
        return {k: v for k, v in asdict(self).items() if v is not None}

    def evaluate(self, cycle, events, history):
        """Return evidence and the bounded measurement window for checkpointing.

        A rolling rule requires exactly one WorldOutcome containing its named
        numeric field in each completed cycle. Cases aggregate substep values
        into that measurement explicitly; missing evidence is an error.
        """
        evidence = {"condition": self.to_dict(), "met": False, "eligible": True}
        if self.kind == "cycle_count":
            evidence["met"] = cycle >= self.count
        elif self.kind == "never":
            evidence["eligible"] = False
        else:
            measurements = [e for e in events if e["kind"] == "WorldOutcome"
                            and e["cycle"] == cycle and self.metric in e["data"]]
            if len(measurements) != 1:
                raise ValueError(f"Terminal metric {self.metric!r} requires exactly one WorldOutcome per cycle")
            measurement = measurements[0]
            value = measurement["data"][self.metric]
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError("Terminal measurement must be a finite number")
            history = (history + [{"cycle": cycle, "value": value, "source_id": measurement["id"]}])[-self.window:]
            eligible = len(history) == self.window
            evidence.update(values=history, eligible=eligible,
                            samples_collected=len(history), warmup_remaining=self.window-len(history))
            if eligible:
                total = math.fsum(p["value"] for p in history)
                if not math.isfinite(total):
                    raise ValueError("Terminal measurement sum must be finite")
                evidence.update(total=total, met=total < self.threshold)
        return evidence, history


@dataclass(frozen=True)
class UIOptions:
    """Presentation only; exported numbers and scientific comparisons stay exact."""
    float_precision: int = 3

    def __post_init__(self):
        if type(self.float_precision) is not int or not 0 <= self.float_precision <= 12:
            raise ValueError("UI float_precision must be an integer from 0 to 12")

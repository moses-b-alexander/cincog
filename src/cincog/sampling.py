"""Versioned, independently keyed draws: scheduling never advances shared RNG state."""
from dataclasses import asdict, dataclass
import math
import random

from .core import digest


def derive_seed(seed: int, *labels) -> int:
    if type(seed) is not int or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    return int(digest(["cincog.seed.v1", seed, *labels])[:16], 16)


@dataclass(frozen=True)
class NormalSampler:
    sd: float = 2.0
    lower: float | None = 0.0
    upper: float | None = 10.0
    version: str = "sha256-python-gauss-v1"

    def __post_init__(self):
        if isinstance(self.sd, bool) or not isinstance(self.sd, (int, float)) or not math.isfinite(self.sd) or self.sd < 0:
            raise ValueError("Normal standard deviation must be finite and nonnegative")
        for bound in (self.lower, self.upper):
            if bound is not None and (isinstance(bound, bool) or not isinstance(bound, (int, float)) or not math.isfinite(bound)):
                raise ValueError("Clipping bounds must be finite numbers or None")
        if self.lower is not None and self.upper is not None and self.lower >= self.upper:
            raise ValueError("lower must be less than upper")
        if self.version != "sha256-python-gauss-v1":
            raise ValueError("Unsupported sampler version")

    def sample(self, mean: float, *, seed: int, cycle: int, site="outcome", draw_index=0):
        if isinstance(mean, bool) or not isinstance(mean, (int, float)) or not math.isfinite(mean):
            raise ValueError("Normal mean must be finite")
        if type(cycle) is not int or cycle < 1 or type(draw_index) is not int or draw_index < 0:
            raise ValueError("Invalid sample cycle/index")
        key = [self.version, seed, cycle, site, draw_index]
        draw_seed = derive_seed(seed, self.version, cycle, site, draw_index)
        z = random.Random(draw_seed).gauss(0.0, 1.0)
        raw = mean + self.sd * z
        if not math.isfinite(raw):
            raise ValueError("Normal draw overflowed; use finite representable parameters")
        value = max(self.lower, raw) if self.lower is not None else raw
        value = min(self.upper, value) if self.upper is not None else value
        return {"distribution": "normal", "parameters": asdict(self), "key": key,
                "key_sha256": digest(key), "draw_seed": draw_seed,
                "latent_mean": mean, "standard_normal": z, "raw": raw, "value": value}

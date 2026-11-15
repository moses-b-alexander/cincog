"""Pure previews of declared numeric rules; never mutate a running experiment."""
import math

from .sampling import NormalSampler


def reward_preview(mean: float, *, sd: float = 2.0, lower: float | None = None,
                   upper: float | None = None, seed: int = 0, cycle: int = 1,
                   site: str = "reward_preview", actor_weights: dict[str, float] | None = None):
    """Preview a normal measurement and optional linear actor rewards.

    Case code supplies the mean. This supports only the declared normal sampler
    and linear mapping; it is not an arbitrary evaluator or expression runner.
    """
    if not isinstance(site, str) or not site.strip():
        raise ValueError("site must be a nonempty sampling-site name")
    weights = {} if actor_weights is None else actor_weights
    if not isinstance(weights, dict):
        raise ValueError("actor_weights must map actor names to finite numbers")
    for actor, weight in weights.items():
        if not isinstance(actor, str) or not actor.strip() or isinstance(weight, bool) or not isinstance(weight, (int, float)) or not math.isfinite(weight):
            raise ValueError("actor_weights must map nonempty actor names to finite numbers")
    sample = NormalSampler(sd, lower, upper).sample(mean, seed=seed, cycle=cycle, site=site)
    rewards = {actor: sample["value"] * weight for actor, weight in weights.items()}
    if not all(math.isfinite(value) for value in rewards.values()):
        raise ValueError("Reward mapping overflowed")
    return {"preview_only": True, "measurement": sample, "rewards": rewards,
            "reward_rule": {"kind": "linear", "actor_weights": dict(weights)},
            "note": "The mean precedes clipping. Preview does not modify a run or rescore a trace."}

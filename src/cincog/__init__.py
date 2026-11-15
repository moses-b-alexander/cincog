"""Phase-based coordination experiments, with optional case convenience imports."""
from .core import (Action, AfterPhase, BeforePhase, Channel, Communication,
                   CommunicationRule, Decision, ExperimentSpec, Phase)
from .evaluation import Evaluator, assess
from .runtime import Checkpoint, ObservationIntervention, Policy, Run
from .tracking import Comparison
from .world import PhaseWorld
from .batch import BatchExperiment, BatchResult, run_batch
from .sampling import NormalSampler
from .termination import TerminalCondition, UIOptions

__version__ = "0.0.1"
__all__ = ["C2Run", "Checkpoint", "compare_fixture", "rescore_export", "Action",
           "Communication", "Decision", "CommunicationRule", "BeforePhase", "AfterPhase", "Evaluator",
           "Channel", "Phase", "ExperimentSpec", "PhaseWorld", "Policy", "Run", "ObservationIntervention",
           "Comparison", "assess", "BatchExperiment", "BatchResult", "run_batch", "NormalSampler", "TerminalCondition", "UIOptions"]


def __getattr__(name):
    # Preserve the first slice's convenience imports without coupling core imports
    # to C2 or its optional numerical/PettingZoo dependencies.
    if name in {"C2Run", "compare_fixture", "rescore_export"}:
        from . import c2
        return getattr(c2, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

"""ww3gym public API."""
from __future__ import annotations

from typing import Any

__all__ = [
    "ActionKind",
    "AuthorityGrant",
    "CapabilityProfile",
    "DependencyKind",
    "InteroperabilityDimension",
    "PlannerCandidate",
    "PlannerEvaluation",
    "PlannerPortfolio",
    "PlannerRole",
    "PlanningDomain",
    "PlanningGym",
    "PlanningIntent",
    "PlanningPhase",
    "ReadinessTier",
    "Receipt",
    "ResilienceBaseline",
    "Standing",
    "TEVVStage",
    "bounded_design_space",
    "planner_league",
]
__version__ = "26.8.12"


def __getattr__(name: str) -> Any:
    if name in __all__:
        from . import runtime
        return getattr(runtime, name)
    raise AttributeError(name)

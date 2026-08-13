"""ww3gym public API."""

from __future__ import annotations

from typing import Any

__all__ = ["ActionKind", "AuthorityGrant", "PlannerRole", "PlanningDomain", "PlanningGym", "PlanningIntent", "Standing"]
__version__ = "26.8.12"


def __getattr__(name: str) -> Any:
    if name in __all__:
        from . import runtime
        return getattr(runtime, name)
    raise AttributeError(name)

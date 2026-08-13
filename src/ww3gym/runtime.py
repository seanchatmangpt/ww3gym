"""Governed synthetic capability-planning façade and CLI."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .core import CorePlanningGym
from .ecosystem import EcosystemMixin
from .models import (
    ActionKind, Admission, AuthorityGrant, PlannerCandidate, PlannerPortfolio, PlannerRole,
    PlanningDomain, PlanningIntent, PlanningPhase, Receipt, Standing,
)


class PlanningGym(EcosystemMixin, CorePlanningGym):
    """Synthetic capability-planning gym; all state changes inherit the core DO kernel."""


def _synthetic_grant() -> AuthorityGrant:
    return AuthorityGrant(
        principal="urn:ww3gym:agent:exercise-controller",
        authority_ref="urn:ww3gym:authority:synthetic-exercise",
        scopes=tuple(ActionKind),
    )


def _demo() -> dict[str, Any]:
    gym = PlanningGym("SYNTHETIC-STEADFAST-LEDGER")
    grant = _synthetic_grant()
    intents = (
        PlanningIntent(
            ActionKind.PROPOSE_REQUIREMENT, PlanningDomain.LOGISTICS,
            {"requirement_id": "LOG-001", "description": "Maintain redundant abstract supply capacity", "priority": "high"},
            grant.principal, grant.authority_ref, ("urn:ww3gym:source:ndpp-public",),
        ),
        PlanningIntent(
            ActionKind.ALLOCATE_CAPACITY, PlanningDomain.LOGISTICS,
            {"requirement_id": "LOG-001", "participant": "ALLY-A", "capacity_units": 40},
            grant.principal, grant.authority_ref, ("urn:ww3gym:selection:fair-share-demo",),
        ),
        PlanningIntent(
            ActionKind.RECORD_CONSENSUS, PlanningDomain.STANDARDIZATION_INTEROPERABILITY,
            {"decision_id": "DEC-001", "participants": ["ALLY-A", "ALLY-B", "ALLY-C"], "outcome": "adopt-common-interface"},
            grant.principal, grant.authority_ref, ("urn:ww3gym:source:human-interoperability-public",),
        ),
        PlanningIntent(
            ActionKind.REVIEW_READINESS, PlanningDomain.LOGISTICS,
            {"review_id": "REV-001", "score": 0.82, "findings": ["redundancy-present", "one-capacity-gap-remains"]},
            grant.principal, grant.authority_ref, ("urn:ww3gym:review:synthetic",),
        ),
    )
    for intent in intents:
        gym.execute(intent, grant)
    verify = gym.verify({"requirements": {"LOG-001": {"domain": "logistics"}}})
    replay = PlanningGym.replay(gym.scenario_id, gym.receipts)
    return {
        "standing": Standing.ALIVE.value if verify["passed"] and replay.state_digest == gym.state_digest else Standing.PARTIAL_ALIVE.value,
        "scenario_id": gym.scenario_id, "receipt_count": len(gym.receipts),
        "final_state_digest": gym.state_digest, "replay_state_digest": replay.state_digest,
        "replay_identical": replay.state_digest == gym.state_digest, "verification": verify,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Governed synthetic capability-planning gym")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("catalog")
    sub.add_parser("demo")
    sub.add_parser("planner-league")
    verify = sub.add_parser("verify-ledger")
    verify.add_argument("--scenario", required=True)
    verify.add_argument("--ledger", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "catalog":
        print(json.dumps(PlanningGym.catalog(), sort_keys=True, indent=2))
        return 0
    if args.command == "demo":
        result = _demo()
        print(json.dumps(result, sort_keys=True, indent=2))
        return 0 if result["standing"] == Standing.ALIVE.value else 2
    if args.command == "planner-league":
        discovery = PlanningGym.discover_autofde_planners()
        if discovery["standing"] != Standing.ALIVE.value:
            print(json.dumps(discovery, sort_keys=True, indent=2))
            return 3
        portfolio = PlanningGym.manufacture_planner_portfolio(
            (f"{item['name']}={item['value']}" for item in discovery["planners"])
        )
        print(json.dumps({
            "standing": portfolio.standing.value,
            "planner_count": len(portfolio.planner_refs), "candidate_count": len(portfolio.candidates),
            "portfolio_digest": portfolio.digest, "reason": portfolio.reason,
            "dimensions": portfolio.dimensions, "do_authority": False,
        }, sort_keys=True, indent=2))
        return 0 if portfolio.standing is Standing.ALIVE else 2
    if args.command == "verify-ledger":
        try:
            receipts = PlanningGym.read_ledger(args.ledger)
            replay = PlanningGym.replay(args.scenario, receipts)
        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            print(json.dumps({"standing": Standing.BLOCKED.value, "reason": str(exc)}, sort_keys=True))
            return 2
        print(json.dumps({
            "standing": Standing.ALIVE.value, "receipt_count": len(receipts), "state_digest": replay.state_digest,
        }, sort_keys=True))
        return 0
    return 2


__all__ = [
    "ActionKind", "Admission", "AuthorityGrant", "PlannerCandidate", "PlannerPortfolio", "PlannerRole",
    "PlanningDomain", "PlanningGym", "PlanningIntent", "PlanningPhase", "Receipt", "Standing", "main",
]

if __name__ == "__main__":
    raise SystemExit(main())

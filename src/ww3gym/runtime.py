"""Governed synthetic 2030 capability-planning façade and CLI."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .core import CorePlanningGym
from .ecosystem import EcosystemMixin
from .models import (
    ActionKind,
    Admission,
    AuthorityGrant,
    CapabilityProfile,
    DependencyKind,
    InteroperabilityDimension,
    PlannerCandidate,
    PlannerEvaluation,
    PlannerPortfolio,
    PlannerRole,
    PlanningDomain,
    PlanningIntent,
    PlanningPhase,
    ReadinessTier,
    Receipt,
    ResilienceBaseline,
    Standing,
    TEVVStage,
)


class PlanningGym(EcosystemMixin, CorePlanningGym):
    """Synthetic capability-planning gym; all state-changing DO inherits the core kernel."""


def bounded_design_space(*args: Any, **kwargs: Any) -> dict[str, Any]:
    return PlanningGym.bounded_design_space(*args, **kwargs)


def planner_league(*args: Any, **kwargs: Any) -> dict[str, Any]:
    return PlanningGym.evaluate_planner_league(*args, **kwargs)


def _synthetic_grant() -> AuthorityGrant:
    return AuthorityGrant(
        principal="urn:ww3gym:agent:exercise-controller",
        authority_ref="urn:ww3gym:authority:synthetic-exercise",
        scopes=tuple(ActionKind),
    )


def _intent(
    grant: AuthorityGrant,
    action: ActionKind,
    domain: PlanningDomain,
    payload: dict[str, Any],
    basis: str,
) -> PlanningIntent:
    return PlanningIntent(action, domain, payload, grant.principal, grant.authority_ref, (basis,))


def _demo() -> dict[str, Any]:
    gym = PlanningGym("SYNTHETIC-2030-CAPABILITY-PROFILE")
    grant = _synthetic_grant()
    setup = (
        _intent(
            grant,
            ActionKind.REGISTER_CAPABILITY_TARGET,
            PlanningDomain.DIGITAL_BACKBONE,
            {"target_id": "T-DB", "profile": "digital_backbone", "desired_score": 0.9, "owner": "ALLY-A"},
            "urn:source:digital-backbone",
        ),
        _intent(
            grant,
            ActionKind.REGISTER_DATA_PRODUCT,
            PlanningDomain.DATA_GOVERNANCE,
            {
                "data_product_id": "DP-1",
                "owner": "ALLY-A",
                "classification": "EXERCISE",
                "metadata": {"schema": "v1"},
                "access_policy": "federated",
                "schema": "urn:synthetic:schema:v1",
                "quality_score": 0.93,
            },
            "urn:source:data-strategy",
        ),
        _intent(
            grant,
            ActionKind.REGISTER_PACE_PLAN,
            PlanningDomain.MISSION_ASSURANCE,
            {"service_id": "SVC-1", "primary": "channel-a", "alternate": "channel-b", "contingency": "channel-c", "emergency": "channel-d"},
            "urn:source:alliance-digital-strategy",
        ),
        _intent(
            grant,
            ActionKind.RECORD_TEVV_EVIDENCE,
            PlanningDomain.AI_ASSURANCE,
            {"evidence_id": "TEVV-1", "profile": "ai_tevv", "stages": [item.value for item in TEVVStage], "result": "pass", "evidence_refs": ["urn:synthetic:test:1"]},
            "urn:source:rapid-adoption",
        ),
        _intent(
            grant,
            ActionKind.REGISTER_INNOVATION_PATH,
            PlanningDomain.INNOVATION_ADOPTION,
            {"path_id": "INNOV-1", "profile": "rapid_adoption", "months_to_adoption": 18, "evidence_refs": ["urn:synthetic:trial:1"]},
            "urn:source:rapid-adoption",
        ),
        _intent(
            grant,
            ActionKind.RECORD_CONSENSUS,
            PlanningDomain.STANDARDIZATION_INTEROPERABILITY,
            {"decision_id": "DEC-1", "participants": ["ALLY-A", "ALLY-B", "ALLY-C"], "outcome": "common-interface"},
            "urn:source:interoperability",
        ),
        _intent(
            grant,
            ActionKind.REVIEW_READINESS,
            PlanningDomain.LOGISTICS,
            {"review_id": "READY-1", "score": 0.82, "findings": ["redundancy-present"], "tier": "tier_2_10_30_days"},
            "urn:source:force-model",
        ),
    )
    for intent in setup:
        gym.execute(intent, grant)
    for profile in CapabilityProfile:
        gym.execute(
            _intent(
                grant,
                ActionKind.ASSESS_PROFILE,
                PlanningDomain.SCIENCE_TECHNOLOGY,
                {"profile": profile.value, "score": 0.9, "evidence_refs": [f"urn:synthetic:evidence:{profile.value}"]},
                f"urn:source:{profile.value}",
            ),
            grant,
        )
    for baseline in ResilienceBaseline:
        gym.execute(
            _intent(
                grant,
                ActionKind.ASSESS_RESILIENCE_BASELINE,
                PlanningDomain.CIVIL_PREPAREDNESS,
                {"baseline": baseline.value, "score": 0.88, "evidence_refs": [f"urn:synthetic:baseline:{baseline.value}"]},
                "urn:source:resilience",
            ),
            grant,
        )
    exercise = (
        (ActionKind.INJECT_RESILIENCE_STRESSOR, {"stressor_id": "STRESS-1", "description": "synthetic communications degradation", "severity": "high"}),
        (ActionKind.RECORD_EXERCISE_OBSERVATION, {"observation_id": "OBS-1", "description": "PACE alternate maintained service", "evidence_refs": ["urn:synthetic:obs:1"]}),
        (ActionKind.REGISTER_LESSON, {"lesson_id": "LESSON-1", "observation_id": "OBS-1", "recommendation": "increase alternate-channel exercise frequency"}),
    )
    for action, payload in exercise:
        gym.execute(_intent(grant, action, PlanningDomain.MISSION_ASSURANCE, payload, "urn:synthetic:exercise"), grant)

    replay = PlanningGym.replay(gym.scenario_id, gym.receipts)
    design = PlanningGym.bounded_design_space(
        {"planner": ["a", "b"], "verification": ["strict", "continuous"], "recovery": ["checkpoint", "replay"]},
        [{"planner": "b", "recovery": "checkpoint"}],
        max_combinations=8,
    )
    evaluations = (
        PlannerEvaluation("planner-a", PlannerRole.ENTERPRISE_ARCHITECT, (PlanningDomain.DIGITAL_BACKBONE,), {"coverage": 0.95, "resilience": 0.82}),
        PlannerEvaluation("planner-b", PlannerRole.ENTERPRISE_ARCHITECT, (PlanningDomain.DIGITAL_BACKBONE,), {"coverage": 0.84, "resilience": 0.96}),
    )
    league = PlanningGym.evaluate_planner_league(
        evaluations,
        domain=PlanningDomain.DIGITAL_BACKBONE,
        role=PlannerRole.ENTERPRISE_ARCHITECT,
    )
    scorecard = gym.scorecard_2030()
    alive = replay.state_digest == gym.state_digest and scorecard["profile_coverage_standing"] == Standing.ALIVE.value
    return {
        "standing": Standing.ALIVE.value if alive else Standing.PARTIAL_ALIVE.value,
        "scenario_id": gym.scenario_id,
        "receipt_count": len(gym.receipts),
        "final_state_digest": gym.state_digest,
        "replay_state_digest": replay.state_digest,
        "replay_identical": replay.state_digest == gym.state_digest,
        "scorecard": scorecard,
        "design_space": {key: value for key, value in design.items() if key != "combinations"},
        "planner_league": league,
        "ocel_event_count": len(gym.to_ocel_payload()["events"]),
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Governed synthetic 2030 capability-planning gym")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("catalog")
    profile = sub.add_parser("profile-2030")
    profile.add_argument("--compact", action="store_true")
    sub.add_parser("demo")
    sub.add_parser("planner-league")
    for name in ("verify-ledger", "scorecard"):
        command = sub.add_parser(name)
        command.add_argument("--scenario", required=True)
        command.add_argument("--ledger", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "catalog":
        print(json.dumps(PlanningGym.catalog(), sort_keys=True, indent=2))
        return 0
    if args.command == "profile-2030":
        result = PlanningGym.profile_2030()
        print(json.dumps(result, sort_keys=True, separators=(",", ":") if args.compact else None, indent=None if args.compact else 2))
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
            f"{item['name']}={item['value']}" for item in discovery["planners"]
        )
        print(
            json.dumps(
                {
                    "standing": portfolio.standing.value,
                    "planner_count": len(portfolio.planner_refs),
                    "candidate_count": len(portfolio.candidates),
                    "portfolio_digest": portfolio.digest,
                    "reason": portfolio.reason,
                    "dimensions": portfolio.dimensions,
                    "do_authority": False,
                },
                sort_keys=True,
                indent=2,
            )
        )
        return 0 if portfolio.standing is Standing.ALIVE else 2
    try:
        receipts = PlanningGym.read_ledger(args.ledger)
        replay = PlanningGym.replay(args.scenario, receipts)
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(json.dumps({"standing": Standing.BLOCKED.value, "reason": str(exc)}, sort_keys=True))
        return 2
    if args.command == "verify-ledger":
        print(json.dumps({"standing": Standing.ALIVE.value, "receipt_count": len(receipts), "state_digest": replay.state_digest}, sort_keys=True))
        return 0
    print(json.dumps(replay.scorecard_2030(), sort_keys=True, indent=2))
    return 0


__all__ = [
    "ActionKind",
    "Admission",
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
    "main",
]

if __name__ == "__main__":
    raise SystemExit(main())

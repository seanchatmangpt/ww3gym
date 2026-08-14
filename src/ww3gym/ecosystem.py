"""Non-actuating ecosystem adapters for AutoFDE, CMCA/DFCM, and process evidence."""
from __future__ import annotations

import importlib.metadata
import itertools
from typing import Any, Iterable, Mapping, Sequence

from .models import (
    DFCM_DIMENSIONS,
    PROFILE_SOURCE_REFS,
    PUBLIC_SOURCE_URLS,
    SAFE_POLICY_REVISION,
    ActionKind,
    CapabilityProfile,
    InteroperabilityDimension,
    Operation,
    PlannerCandidate,
    PlannerEvaluation,
    PlannerPortfolio,
    PlannerRole,
    PlanningDomain,
    PlanningPhase,
    ReadinessTier,
    ResilienceBaseline,
    Standing,
    contains_prohibited,
    score_ok,
)


class EcosystemMixin:
    @staticmethod
    def catalog() -> dict[str, Any]:
        return {
            "standing": Standing.ALIVE.value,
            "policy_revision": SAFE_POLICY_REVISION,
            "operation_model": [item.value for item in Operation],
            "phases": [item.value for item in PlanningPhase],
            "domains": [item.value for item in PlanningDomain],
            "actions": [item.value for item in ActionKind],
            "profiles_2030": [
                {"profile": item.value, "source_ref": PROFILE_SOURCE_REFS[item]}
                for item in CapabilityProfile
            ],
            "resilience_baselines": [item.value for item in ResilienceBaseline],
            "interoperability_dimensions": [item.value for item in InteroperabilityDimension],
            "readiness_tiers": [item.value for item in ReadinessTier],
            "planner_roles": [item.value for item in PlannerRole],
            "dfcm_dimensions": list(DFCM_DIMENSIONS),
            "public_sources": PUBLIC_SOURCE_URLS,
            "gymact_bridge": {
                "operation": Operation.ACT.value,
                "pack": "gymact-bridge-pack",
                "consequence": "DO",
                "policy_revision": SAFE_POLICY_REVISION,
                "authority_required": True,
            },
            "autofde_bridge": {
                "entry_point_group": "autofde_lab.solvers",
                "consequence": "SELECT_CONSTRUCT_ONLY",
                "planner_output_authority": False,
            },
            "process_mining_bridge": {
                "shape": "wasm4pm-compatible-ocel",
                "source": "receipt-ledger",
                "actuation_authority": False,
            },
        }

    @staticmethod
    def profile_2030() -> dict[str, Any]:
        return {
            "standing": Standing.ALIVE.value,
            "profile_count": len(CapabilityProfile),
            "profiles": [
                {
                    "profile": item.value,
                    "source_ref": PROFILE_SOURCE_REFS[item],
                    "source": PUBLIC_SOURCE_URLS[PROFILE_SOURCE_REFS[item]],
                }
                for item in CapabilityProfile
            ],
            "resilience_baselines": [item.value for item in ResilienceBaseline],
            "interoperability_dimensions": [item.value for item in InteroperabilityDimension],
            "readiness_tiers": [item.value for item in ReadinessTier],
            "disclaimer": "Public capability-profile classification only; not NATO certification, endorsement, operational readiness, or authority.",
        }

    @staticmethod
    def discover_autofde_planners() -> dict[str, Any]:
        """Discover installed AutoFDE solvers without importing or executing them."""
        try:
            entry_points = importlib.metadata.entry_points()
            selected = (
                entry_points.select(group="autofde_lab.solvers")
                if hasattr(entry_points, "select")
                else entry_points.get("autofde_lab.solvers", ())
            )
        except (ImportError, ModuleNotFoundError, AttributeError) as exc:
            return {
                "standing": Standing.UNSUPPORTED.value,
                "reason": f"UNSUPPORTED:AUTOFDE_ENTRYPOINT_DISCOVERY:{type(exc).__name__}",
                "planners": [],
            }
        planners = sorted(
            ({"name": ep.name, "value": ep.value} for ep in selected),
            key=lambda item: (item["name"], item["value"]),
        )
        if not planners:
            return {
                "standing": Standing.UNSUPPORTED.value,
                "reason": "UNSUPPORTED:AUTOFDE_NOT_INSTALLED_OR_NO_SOLVER_ENTRYPOINTS",
                "planners": [],
            }
        return {
            "standing": Standing.ALIVE.value,
            "reason": "OBSERVED:AUTOFDE_SOLVER_ENTRYPOINTS",
            "planners": planners,
        }

    @staticmethod
    def manufacture_planner_portfolio(
        planner_refs: Iterable[str],
        *,
        roles: Iterable[PlannerRole] = tuple(PlannerRole),
        domains: Iterable[PlanningDomain] = tuple(PlanningDomain),
        max_candidates: int = 4096,
    ) -> PlannerPortfolio:
        """Manufacture the reversible planner×role×domain surface; never execute it."""
        planners = tuple(sorted(set(str(item) for item in planner_refs if str(item))))
        role_values = tuple(sorted(set(roles), key=lambda item: item.value))
        domain_values = tuple(sorted(set(domains), key=lambda item: item.value))
        if not planners:
            return PlannerPortfolio(
                Standing.UNSUPPORTED,
                (),
                (),
                DFCM_DIMENSIONS,
                "UNSUPPORTED:NO_PLANNERS_DISCOVERED",
            )
        requested = len(planners) * len(role_values) * len(domain_values)
        if max_candidates < 1 or requested > max_candidates:
            return PlannerPortfolio(
                Standing.REFUSED,
                (),
                planners,
                DFCM_DIMENSIONS,
                f"REFUSED:CANDIDATE_BUDGET_EXCEEDED:{requested}>{max_candidates}",
            )
        candidates = tuple(
            PlannerCandidate(
                planner_ref=planner,
                role=role,
                domain=domain,
                objective=f"maximize:{domain.value}:{role.value}:synthetic-readiness",
                observation_projection=f"urn:ww3gym:observation:{domain.value}",
                action_projection=tuple(ActionKind),
            )
            for planner in planners
            for role in role_values
            for domain in domain_values
        )
        return PlannerPortfolio(
            Standing.ALIVE,
            candidates,
            planners,
            DFCM_DIMENSIONS,
            "CONSTRUCTED:REVERSIBLE_PLANNER_PORTFOLIO",
        )

    @staticmethod
    def bounded_design_space(
        dimensions: Mapping[str, Sequence[Any]],
        incompatibilities: Sequence[Mapping[str, Any]] = (),
        *,
        max_combinations: int = 10_000,
    ) -> dict[str, Any]:
        """Enumerate every lawful bounded reversible combination; never actuate."""
        if contains_prohibited({"dimensions": dimensions, "incompatibilities": incompatibilities}):
            return {
                "standing": Standing.REFUSED.value,
                "reason": "REFUSED:OUT_OF_SCOPE_OPERATIONAL_PLANNING",
                "combinations": [],
                "actuation_authority": False,
            }
        names = sorted(dimensions)
        theoretical = 1
        for name in names:
            theoretical *= len(dimensions[name])
        if max_combinations < 1 or theoretical > max_combinations:
            return {
                "standing": Standing.BLOCKED.value,
                "reason": "BLOCKED:DESIGN_SPACE_BOUND_EXCEEDED",
                "theoretical": theoretical,
                "max_combinations": max_combinations,
                "combinations": [],
                "actuation_authority": False,
            }
        lawful: list[dict[str, Any]] = []
        excluded = 0
        for values in itertools.product(*(dimensions[name] for name in names)):
            item = dict(zip(names, values, strict=True))
            if any(all(item.get(key) == value for key, value in rule.items()) for rule in incompatibilities):
                excluded += 1
                continue
            lawful.append(item)
        return {
            "standing": Standing.ALIVE.value,
            "theoretical": theoretical,
            "excluded": excluded,
            "lawful": len(lawful),
            "combinations": lawful,
            "actuation_authority": False,
        }

    @staticmethod
    def evaluate_planner_league(
        candidates: Sequence[PlannerEvaluation],
        *,
        domain: PlanningDomain,
        role: PlannerRole,
    ) -> dict[str, Any]:
        """Build deterministic rankings and Pareto frontier from observed evaluation metrics."""
        admitted = [item for item in candidates if item.role == role and domain in item.domains]
        for item in admitted:
            if not item.metrics or any(not score_ok(value) for value in item.metrics.values()):
                return {
                    "standing": Standing.REFUSED.value,
                    "reason": f"REFUSED:INVALID_PLANNER_METRICS:{item.planner_ref}",
                    "actuation_authority": False,
                }
        metric_names = sorted({name for item in admitted for name in item.metrics})

        def dominates(left: PlannerEvaluation, right: PlannerEvaluation) -> bool:
            left_values = [left.metrics.get(name, 0.0) for name in metric_names]
            right_values = [right.metrics.get(name, 0.0) for name in metric_names]
            return all(a >= b for a, b in zip(left_values, right_values, strict=True)) and any(
                a > b for a, b in zip(left_values, right_values, strict=True)
            )

        frontier = sorted(
            item.planner_ref
            for item in admitted
            if not any(dominates(other, item) for other in admitted if other is not item)
        )
        ranking = sorted(
            (
                {
                    "planner_ref": item.planner_ref,
                    "score": sum(item.metrics.values()) / len(item.metrics),
                    "metrics": dict(sorted(item.metrics.items())),
                    "evidence_refs": item.evidence_refs,
                }
                for item in admitted
            ),
            key=lambda item: (-item["score"], item["planner_ref"]),
        )
        return {
            "standing": Standing.ALIVE.value if admitted else Standing.UNSUPPORTED.value,
            "reason": "OBSERVED:EVALUATION_PORTFOLIO" if admitted else "UNSUPPORTED:NO_ADMITTED_PLANNER_EVALUATIONS",
            "domain": domain.value,
            "role": role.value,
            "admitted_count": len(admitted),
            "metric_names": metric_names,
            "pareto_frontier": frontier,
            "ranking": ranking,
            "actuation_authority": False,
        }

    def to_ocel_payload(self) -> dict[str, Any]:
        """Project receipt evidence into the wasm4pm-compatible OCEL seam."""
        run_id = f"urn:ww3gym:plan-run:{self.scenario_id}"
        events = []
        for index, receipt in enumerate(self.receipts):
            events.append(
                {
                    "id": receipt.receipt_id,
                    "type": receipt.capability_ref,
                    "time": index,
                    "attributes": [
                        {"name": "standing", "value": receipt.standing},
                        {"name": "world_changed", "value": receipt.world_changed},
                        {"name": "pre_state_digest", "value": receipt.pre_state_digest},
                        {"name": "post_state_digest", "value": receipt.post_state_digest},
                        {"name": "selection_digest", "value": receipt.selection_digest},
                        {"name": "reason", "value": receipt.reason},
                        {"name": "digest_algorithm", "value": receipt.digest_algorithm},
                    ],
                    "relationships": [{"objectId": run_id, "qualifier": "plan-run"}],
                }
            )
        return {
            "events": events,
            "objects": [{"id": run_id, "type": "PlanRun", "attributes": []}],
            "eventTypes": [],
            "objectTypes": [],
        }

    def to_wasm4pm_ocel_log(self) -> Any:
        try:
            from wasm4pm_compat_pydantic.generated import OcelLog  # type: ignore
        except ImportError as exc:
            raise RuntimeError("UNSUPPORTED:WASM4PM_COMPAT_NOT_INSTALLED") from exc
        payload = self.to_ocel_payload()
        model_validate = getattr(OcelLog, "model_validate", None)
        return model_validate(payload) if callable(model_validate) else OcelLog(**payload)

"""Non-actuating ecosystem adapters for AutoFDE DfCM and wasm4pm process evidence."""

from __future__ import annotations

import importlib.metadata
from typing import Any, Iterable

from .models import (
    DFCM_DIMENSIONS, SAFE_POLICY_REVISION, ActionKind, Operation, PlannerCandidate,
    PlannerPortfolio, PlannerRole, PlanningDomain, PlanningPhase, Standing,
)


class EcosystemMixin:
    @staticmethod
    def catalog() -> dict[str, Any]:
        return {
            "standing": Standing.ALIVE.value,
            "operation_model": [item.value for item in Operation],
            "phases": [item.value for item in PlanningPhase],
            "domains": [item.value for item in PlanningDomain],
            "actions": [item.value for item in ActionKind],
            "planner_roles": [item.value for item in PlannerRole],
            "dfcm_dimensions": list(DFCM_DIMENSIONS),
            "gymact_bridge": {
                "operation": Operation.ACT.value, "pack": "gymact-bridge-pack",
                "consequence": "DO", "policy_revision": SAFE_POLICY_REVISION,
            },
            "autofde_bridge": {
                "entry_point_group": "autofde_lab.solvers", "consequence": "SELECT_CONSTRUCT_ONLY",
            },
            "process_mining_bridge": {"shape": "wasm4pm-compatible-ocel", "source": "receipt-ledger"},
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
                "reason": f"UNSUPPORTED:AUTOFDE_ENTRYPOINT_DISCOVERY:{type(exc).__name__}", "planners": [],
            }
        planners = sorted(
            ({"name": ep.name, "value": ep.value} for ep in selected),
            key=lambda item: (item["name"], item["value"]),
        )
        if not planners:
            return {
                "standing": Standing.UNSUPPORTED.value,
                "reason": "UNSUPPORTED:AUTOFDE_NOT_INSTALLED_OR_NO_SOLVER_ENTRYPOINTS", "planners": [],
            }
        return {"standing": Standing.ALIVE.value, "reason": "OBSERVED:AUTOFDE_SOLVER_ENTRYPOINTS", "planners": planners}

    @staticmethod
    def manufacture_planner_portfolio(
        planner_refs: Iterable[str], *, roles: Iterable[PlannerRole] = tuple(PlannerRole),
        domains: Iterable[PlanningDomain] = tuple(PlanningDomain), max_candidates: int = 4096,
    ) -> PlannerPortfolio:
        """Manufacture the reversible planner×role×domain surface; never execute it."""
        planners = tuple(sorted(set(str(item) for item in planner_refs if str(item))))
        role_values = tuple(sorted(set(roles), key=lambda item: item.value))
        domain_values = tuple(sorted(set(domains), key=lambda item: item.value))
        if not planners:
            return PlannerPortfolio(Standing.UNSUPPORTED, (), (), DFCM_DIMENSIONS, "UNSUPPORTED:NO_PLANNERS_DISCOVERED")
        requested = len(planners) * len(role_values) * len(domain_values)
        if max_candidates < 1 or requested > max_candidates:
            return PlannerPortfolio(
                Standing.REFUSED, (), planners, DFCM_DIMENSIONS,
                f"REFUSED:CANDIDATE_BUDGET_EXCEEDED:{requested}>{max_candidates}",
            )
        candidates = tuple(
            PlannerCandidate(
                planner_ref=planner, role=role, domain=domain,
                objective=f"maximize:{domain.value}:{role.value}:synthetic-readiness",
                observation_projection=f"urn:ww3gym:observation:{domain.value}",
                action_projection=tuple(ActionKind),
            )
            for planner in planners for role in role_values for domain in domain_values
        )
        return PlannerPortfolio(
            Standing.ALIVE, candidates, planners, DFCM_DIMENSIONS,
            "CONSTRUCTED:REVERSIBLE_PLANNER_PORTFOLIO",
        )

    def to_ocel_payload(self) -> dict[str, Any]:
        """Project receipt evidence into the wasm4pm-compatible OCEL seam."""
        run_id = f"urn:ww3gym:plan-run:{self.scenario_id}"
        events = []
        for index, receipt in enumerate(self.receipts):
            events.append({
                "id": receipt.receipt_id, "type": receipt.capability_ref, "time": index,
                "attributes": [
                    {"name": "standing", "value": receipt.standing},
                    {"name": "world_changed", "value": receipt.world_changed},
                    {"name": "pre_state_digest", "value": receipt.pre_state_digest},
                    {"name": "post_state_digest", "value": receipt.post_state_digest},
                    {"name": "selection_digest", "value": receipt.selection_digest},
                    {"name": "reason", "value": receipt.reason},
                ],
                "relationships": [{"objectId": run_id, "qualifier": "plan-run"}],
            })
        return {
            "events": events,
            "objects": [{"id": run_id, "type": "PlanRun", "attributes": []}],
            "eventTypes": [], "objectTypes": [],
        }

    def to_wasm4pm_ocel_log(self) -> Any:
        try:
            from wasm4pm_compat_pydantic.generated import OcelLog  # type: ignore
        except ImportError as exc:
            raise RuntimeError("UNSUPPORTED:WASM4PM_COMPAT_NOT_INSTALLED") from exc
        payload = self.to_ocel_payload()
        model_validate = getattr(OcelLog, "model_validate", None)
        return model_validate(payload) if callable(model_validate) else OcelLog(**payload)

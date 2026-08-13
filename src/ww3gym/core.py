"""Exclusive local DO kernel: admit -> construct -> mutate -> receipt -> replay."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping

from .models import (
    ACTION_PHASE, SAFE_POLICY_REVISION, ActionKind, Admission, AuthorityGrant,
    Operation, PlanningDomain, PlanningIntent, PlanningPhase, Receipt, Standing,
    contains_prohibited, digest,
)


@dataclass
class CorePlanningGym:
    scenario_id: str
    state: dict[str, Any] = field(init=False)
    receipts: list[Receipt] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.scenario_id.startswith("SYNTHETIC-"):
            raise ValueError("REFUSED:SCENARIO_MUST_BE_SYNTHETIC")
        self.state = {
            "scenario_id": self.scenario_id,
            "phase": PlanningPhase.POLITICAL_GUIDANCE.value,
            "requirements": {}, "allocations": {}, "consensus": [], "stressors": [], "reviews": [],
        }

    @property
    def state_digest(self) -> str:
        return digest(self.state)

    def observe(self) -> dict[str, Any]:
        return {"state": json.loads(json.dumps(self.state)), "state_digest": self.state_digest}

    def admit(self, intent: PlanningIntent, grant: AuthorityGrant | None) -> Admission:
        if contains_prohibited({"action": intent.action.value, "payload": intent.payload}):
            return Admission(False, Standing.REFUSED, "REFUSED:OUT_OF_SCOPE_OPERATIONAL_PLANNING")
        if grant is None:
            return Admission(False, Standing.REFUSED, "REFUSED:AUTHORITY_REQUIRED")
        if not grant.admits(intent):
            return Admission(False, Standing.REFUSED, "REFUSED:AUTHORITY_SCOPE_MISMATCH")

        required: dict[ActionKind, tuple[str, ...]] = {
            ActionKind.PROPOSE_REQUIREMENT: ("requirement_id", "description", "priority"),
            ActionKind.ALLOCATE_CAPACITY: ("requirement_id", "participant", "capacity_units"),
            ActionKind.RECORD_CONSENSUS: ("decision_id", "participants", "outcome"),
            ActionKind.INJECT_RESILIENCE_STRESSOR: ("stressor_id", "description", "severity"),
            ActionKind.REVIEW_READINESS: ("review_id", "score", "findings"),
        }
        missing = [name for name in required[intent.action] if name not in intent.payload]
        if missing:
            return Admission(False, Standing.REFUSED, f"REFUSED:MISSING_FIELDS:{','.join(missing)}")
        if intent.action is ActionKind.ALLOCATE_CAPACITY:
            units = intent.payload.get("capacity_units")
            if isinstance(units, bool) or not isinstance(units, (int, float)) or units < 0:
                return Admission(False, Standing.REFUSED, "REFUSED:INVALID_CAPACITY_UNITS")
        if intent.action is ActionKind.REVIEW_READINESS:
            score = intent.payload.get("score")
            if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 1:
                return Admission(False, Standing.REFUSED, "REFUSED:READINESS_SCORE_OUT_OF_RANGE")
        return Admission(True, Standing.ALIVE, "ADMITTED:SAFE_SYNTHETIC_CAPABILITY_PLANNING")

    def construct(self, intent: PlanningIntent) -> dict[str, Any]:
        """Construct a reversible candidate effect. This has no DO authority."""
        return {
            "kind": intent.action.value,
            "domain": intent.domain.value,
            "phase": ACTION_PHASE[intent.action].value,
            "payload": json.loads(json.dumps(intent.payload, sort_keys=True)),
        }

    def execute(self, intent: PlanningIntent, grant: AuthorityGrant | None) -> Receipt:
        pre = self.state_digest
        admission = self.admit(intent, grant)
        parents = (self.receipts[-1].receipt_id,) if self.receipts else ()
        if not admission.admitted:
            receipt = self._mint_receipt(intent, admission.standing, admission.reason, (), pre, pre, False, parents)
            self.receipts.append(receipt)
            return receipt

        candidate = self.construct(intent)
        self._apply_effect(candidate)
        post = self.state_digest
        receipt = self._mint_receipt(intent, Standing.ALIVE, admission.reason, (candidate,), pre, post, pre != post, parents)
        self.receipts.append(receipt)
        return receipt

    def _mint_receipt(
        self, intent: PlanningIntent, standing: Standing, reason: str,
        effects: tuple[dict[str, Any], ...], pre: str, post: str, changed: bool,
        parents: tuple[str, ...],
    ) -> Receipt:
        identity = {
            "episode_id": self.scenario_id, "operation": Operation.ACT.value,
            "standing": standing.value, "capability_ref": intent.capability_ref,
            "authority_ref": intent.authority_ref, "principal": intent.principal,
            "policy_revision": SAFE_POLICY_REVISION, "intended_effects": effects,
            "pre_state_digest": pre, "post_state_digest": post,
            "selection_digest": intent.selection_digest,
            "selection_basis_refs": intent.selection_basis_refs,
            "parent_receipt_ids": parents, "reason": reason,
        }
        return Receipt(
            receipt_id=digest(identity), episode_id=self.scenario_id, operation=Operation.ACT.value,
            standing=standing.value, subject_ref=f"urn:ww3gym:scenario:{self.scenario_id}",
            capability_ref=intent.capability_ref, authority_ref=intent.authority_ref,
            principal=intent.principal, policy_revision=SAFE_POLICY_REVISION,
            intended_effects=effects, pre_state_digest=pre, post_state_digest=post,
            world_changed=changed, verified=None, selection_digest=intent.selection_digest,
            selection_basis_refs=intent.selection_basis_refs, parent_receipt_ids=parents, reason=reason,
        )

    def _apply_effect(self, effect: Mapping[str, Any]) -> None:
        kind = ActionKind(str(effect["kind"]))
        payload = dict(effect["payload"])
        domain = str(effect["domain"])
        self.state["phase"] = str(effect["phase"])
        if kind is ActionKind.PROPOSE_REQUIREMENT:
            rid = str(payload["requirement_id"])
            self.state["requirements"][rid] = {
                "domain": domain, "description": str(payload["description"]), "priority": str(payload["priority"]),
            }
        elif kind is ActionKind.ALLOCATE_CAPACITY:
            rid, participant = str(payload["requirement_id"]), str(payload["participant"])
            self.state["allocations"][f"{rid}:{participant}"] = {
                "domain": domain, "requirement_id": rid, "participant": participant,
                "capacity_units": payload["capacity_units"],
            }
        elif kind is ActionKind.RECORD_CONSENSUS:
            self.state["consensus"].append({
                "domain": domain, "decision_id": str(payload["decision_id"]),
                "participants": sorted(str(x) for x in payload["participants"]),
                "outcome": str(payload["outcome"]),
            })
        elif kind is ActionKind.INJECT_RESILIENCE_STRESSOR:
            self.state["stressors"].append({
                "domain": domain, "stressor_id": str(payload["stressor_id"]),
                "description": str(payload["description"]), "severity": str(payload["severity"]),
            })
        elif kind is ActionKind.REVIEW_READINESS:
            self.state["reviews"].append({
                "domain": domain, "review_id": str(payload["review_id"]),
                "score": float(payload["score"]), "findings": [str(x) for x in payload["findings"]],
            })

    def verify(self, expected: Mapping[str, Any]) -> dict[str, Any]:
        passed = self._subset(expected, self.state)
        return {
            "operation": Operation.VERIFY.value,
            "standing": Standing.ALIVE.value if passed else Standing.PARTIAL_ALIVE.value,
            "passed": passed, "expected": expected, "state_digest": self.state_digest,
        }

    @staticmethod
    def _subset(expected: Any, observed: Any) -> bool:
        if isinstance(expected, Mapping):
            return isinstance(observed, Mapping) and all(
                key in observed and CorePlanningGym._subset(value, observed[key])
                for key, value in expected.items()
            )
        return expected == observed

    def write_ledger(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r.as_dict(), sort_keys=True) + "\n" for r in self.receipts), encoding="utf-8")

    @classmethod
    def read_ledger(cls, path: Path) -> list[Receipt]:
        if not path.exists():
            return []
        return [Receipt.from_dict(json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line]

    @classmethod
    def replay(cls, scenario_id: str, receipts: Iterable[Receipt]) -> "CorePlanningGym":
        gym = cls(scenario_id)
        previous_receipt: str | None = None
        for receipt in receipts:
            if receipt.episode_id != scenario_id:
                raise ValueError("BLOCKED:REPLAY_EPISODE_MISMATCH")
            expected_parents = (previous_receipt,) if previous_receipt else ()
            if receipt.parent_receipt_ids != expected_parents:
                raise ValueError("BLOCKED:REPLAY_PARENT_CHAIN_MISMATCH")
            if gym.state_digest != receipt.pre_state_digest:
                raise ValueError("BLOCKED:REPLAY_PRE_STATE_DIGEST_MISMATCH")
            if receipt.standing == Standing.ALIVE.value:
                for effect in receipt.intended_effects:
                    if contains_prohibited(effect):
                        raise ValueError("REFUSED:OUT_OF_SCOPE_OPERATIONAL_PLANNING")
                    gym._apply_effect(effect)
            if gym.state_digest != receipt.post_state_digest:
                raise ValueError("BLOCKED:REPLAY_POST_STATE_DIGEST_MISMATCH")
            gym.receipts.append(receipt)
            previous_receipt = receipt.receipt_id
        return gym

    @staticmethod
    def to_gymact_intent(intent: PlanningIntent, episode_id: str) -> Any:
        """Late-bound compatibility adapter; this function never grants authority."""
        try:
            from gymact.models import ActuationIntent  # type: ignore
        except ImportError as exc:
            raise RuntimeError("UNSUPPORTED:GYMACT_NOT_INSTALLED") from exc
        return ActuationIntent(
            episode_id=episode_id, capability=intent.capability_ref, payload=intent.payload,
            authority_ref=intent.authority_ref, principal=intent.principal,
            idempotency_key=intent.selection_digest,
        )

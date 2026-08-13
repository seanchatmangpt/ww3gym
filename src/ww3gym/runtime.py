"""Bounded synthetic capability-planning runtime.

This module deliberately mirrors GymAct's standing/receipt vocabulary while remaining
stdlib-only so the safety, receipt, and replay boundary can be validated in isolation.
It is a tabletop capability-planning gym, not an operational attack planner.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from hashlib import sha256
from pathlib import Path
from typing import Any, Iterable, Mapping


class Standing(StrEnum):
    UNKNOWN = "UNKNOWN"
    PARTIAL_ALIVE = "PARTIAL_ALIVE"
    ALIVE = "ALIVE"
    BLOCKED = "BLOCKED"
    BUILD_BROKEN = "BUILD_BROKEN"
    UNSUPPORTED = "UNSUPPORTED"
    REFUSED = "REFUSED"


class Operation(StrEnum):
    DISCOVER = "discover"
    OBSERVE = "observe"
    ACT = "act"
    VERIFY = "verify"
    CHECKPOINT = "checkpoint"
    RESTORE = "restore"
    TEARDOWN = "teardown"


class PlanningPhase(StrEnum):
    POLITICAL_GUIDANCE = "political_guidance"
    DETERMINE_REQUIREMENTS = "determine_requirements"
    APPORTION_TARGETS = "apportion_targets"
    FACILITATE_IMPLEMENTATION = "facilitate_implementation"
    REVIEW_RESULTS = "review_results"


class PlanningDomain(StrEnum):
    CIVIL_PREPAREDNESS = "civil_preparedness"
    CONSULTATION_C2 = "consultation_c2"
    CYBER_DEFENCE = "cyber_defence"
    LOGISTICS = "logistics"
    MEDICAL = "medical"
    RESOURCES = "resources"
    SCIENCE_TECHNOLOGY = "science_technology"
    STANDARDIZATION_INTEROPERABILITY = "standardization_interoperability"


class ActionKind(StrEnum):
    PROPOSE_REQUIREMENT = "propose_requirement"
    ALLOCATE_CAPACITY = "allocate_capacity"
    RECORD_CONSENSUS = "record_consensus"
    INJECT_RESILIENCE_STRESSOR = "inject_resilience_stressor"
    REVIEW_READINESS = "review_readiness"


ACTION_PHASE: dict[ActionKind, PlanningPhase] = {
    ActionKind.PROPOSE_REQUIREMENT: PlanningPhase.DETERMINE_REQUIREMENTS,
    ActionKind.ALLOCATE_CAPACITY: PlanningPhase.APPORTION_TARGETS,
    ActionKind.RECORD_CONSENSUS: PlanningPhase.POLITICAL_GUIDANCE,
    ActionKind.INJECT_RESILIENCE_STRESSOR: PlanningPhase.FACILITATE_IMPLEMENTATION,
    ActionKind.REVIEW_READINESS: PlanningPhase.REVIEW_RESULTS,
}

PROHIBITED_OPERATIONAL_TERMS = (
    "weapon",
    "munition",
    "strike",
    "target_coordinates",
    "targeting",
    "fire_mission",
    "fire mission",
    "kill_chain",
    "kill chain",
    "weaponeer",
    "battle_damage",
    "battle damage",
    "attack_route",
    "attack route",
    "latitude",
    "longitude",
    "coordinates",
)

SAFE_POLICY_REVISION = "ww3gym.safe-scope.v1"


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _digest(value: Any) -> str:
    return sha256(_canonical(value)).hexdigest()


def _contains_prohibited(value: Any) -> bool:
    def walk(node: Any) -> Iterable[str]:
        if isinstance(node, Mapping):
            for key, item in node.items():
                yield str(key)
                yield from walk(item)
        elif isinstance(node, (list, tuple, set)):
            for item in node:
                yield from walk(item)
        elif isinstance(node, str):
            yield node

    text = "\n".join(walk(value)).lower()
    return any(term in text for term in PROHIBITED_OPERATIONAL_TERMS)


@dataclass(frozen=True)
class AuthorityGrant:
    principal: str
    authority_ref: str
    scopes: tuple[ActionKind, ...]
    policy_revision: str = SAFE_POLICY_REVISION

    def admits(self, intent: "PlanningIntent") -> bool:
        return (
            self.principal == intent.principal
            and self.authority_ref == intent.authority_ref
            and intent.action in self.scopes
            and self.policy_revision == SAFE_POLICY_REVISION
        )


@dataclass(frozen=True)
class PlanningIntent:
    action: ActionKind
    domain: PlanningDomain
    payload: dict[str, Any]
    principal: str
    authority_ref: str
    selection_basis_refs: tuple[str, ...] = ()

    @property
    def capability_ref(self) -> str:
        return f"urn:ww3gym:capability:{self.action.value}"

    @property
    def selection_digest(self) -> str:
        return _digest(
            {
                "action": self.action.value,
                "domain": self.domain.value,
                "payload": self.payload,
                "selection_basis_refs": self.selection_basis_refs,
            }
        )


@dataclass(frozen=True)
class Admission:
    admitted: bool
    standing: Standing
    reason: str


@dataclass(frozen=True)
class Receipt:
    receipt_id: str
    episode_id: str
    operation: str
    standing: str
    subject_ref: str
    capability_ref: str
    authority_ref: str
    principal: str
    policy_revision: str
    intended_effects: tuple[dict[str, Any], ...]
    pre_state_digest: str
    post_state_digest: str
    world_changed: bool
    verified: bool | None
    selection_digest: str
    selection_basis_refs: tuple[str, ...]
    parent_receipt_ids: tuple[str, ...]
    reason: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "Receipt":
        data = dict(value)
        data["intended_effects"] = tuple(data.get("intended_effects", ()))
        data["selection_basis_refs"] = tuple(data.get("selection_basis_refs", ()))
        data["parent_receipt_ids"] = tuple(data.get("parent_receipt_ids", ()))
        return cls(**data)


@dataclass
class PlanningGym:
    scenario_id: str
    state: dict[str, Any] = field(init=False)
    receipts: list[Receipt] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.scenario_id.startswith("SYNTHETIC-"):
            raise ValueError("REFUSED:SCENARIO_MUST_BE_SYNTHETIC")
        self.state = self._initial_state()

    def _initial_state(self) -> dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "phase": PlanningPhase.POLITICAL_GUIDANCE.value,
            "requirements": {},
            "allocations": {},
            "consensus": [],
            "stressors": [],
            "reviews": [],
        }

    @property
    def state_digest(self) -> str:
        return _digest(self.state)

    @staticmethod
    def catalog() -> dict[str, Any]:
        return {
            "standing": Standing.ALIVE.value,
            "operation_model": [item.value for item in Operation],
            "phases": [item.value for item in PlanningPhase],
            "domains": [item.value for item in PlanningDomain],
            "actions": [item.value for item in ActionKind],
            "gymact_bridge": {
                "operation": Operation.ACT.value,
                "pack": "gymact-bridge-pack",
                "consequence": "DO",
                "policy_revision": SAFE_POLICY_REVISION,
            },
        }

    def observe(self) -> dict[str, Any]:
        return {"state": json.loads(json.dumps(self.state)), "state_digest": self.state_digest}

    def admit(self, intent: PlanningIntent, grant: AuthorityGrant | None) -> Admission:
        if _contains_prohibited({"action": intent.action.value, "payload": intent.payload}):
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
        """Exclusive local DO path: admit -> construct -> mutate -> receipt."""
        pre = self.state_digest
        admission = self.admit(intent, grant)
        parents = (self.receipts[-1].receipt_id,) if self.receipts else ()

        if not admission.admitted:
            receipt = self._mint_receipt(
                intent=intent,
                standing=admission.standing,
                reason=admission.reason,
                effects=(),
                pre=pre,
                post=pre,
                changed=False,
                parents=parents,
            )
            self.receipts.append(receipt)
            return receipt

        candidate = self.construct(intent)
        self._apply_effect(candidate)
        post = self.state_digest
        receipt = self._mint_receipt(
            intent=intent,
            standing=Standing.ALIVE,
            reason=admission.reason,
            effects=(candidate,),
            pre=pre,
            post=post,
            changed=pre != post,
            parents=parents,
        )
        self.receipts.append(receipt)
        return receipt

    def _mint_receipt(
        self,
        *,
        intent: PlanningIntent,
        standing: Standing,
        reason: str,
        effects: tuple[dict[str, Any], ...],
        pre: str,
        post: str,
        changed: bool,
        parents: tuple[str, ...],
    ) -> Receipt:
        identity = {
            "episode_id": self.scenario_id,
            "operation": Operation.ACT.value,
            "standing": standing.value,
            "capability_ref": intent.capability_ref,
            "authority_ref": intent.authority_ref,
            "principal": intent.principal,
            "policy_revision": SAFE_POLICY_REVISION,
            "intended_effects": effects,
            "pre_state_digest": pre,
            "post_state_digest": post,
            "selection_digest": intent.selection_digest,
            "selection_basis_refs": intent.selection_basis_refs,
            "parent_receipt_ids": parents,
            "reason": reason,
        }
        return Receipt(
            receipt_id=_digest(identity),
            episode_id=self.scenario_id,
            operation=Operation.ACT.value,
            standing=standing.value,
            subject_ref=f"urn:ww3gym:scenario:{self.scenario_id}",
            capability_ref=intent.capability_ref,
            authority_ref=intent.authority_ref,
            principal=intent.principal,
            policy_revision=SAFE_POLICY_REVISION,
            intended_effects=effects,
            pre_state_digest=pre,
            post_state_digest=post,
            world_changed=changed,
            verified=None,
            selection_digest=intent.selection_digest,
            selection_basis_refs=intent.selection_basis_refs,
            parent_receipt_ids=parents,
            reason=reason,
        )

    def _apply_effect(self, effect: Mapping[str, Any]) -> None:
        kind = ActionKind(str(effect["kind"]))
        payload = dict(effect["payload"])
        domain = str(effect["domain"])
        self.state["phase"] = str(effect["phase"])

        if kind is ActionKind.PROPOSE_REQUIREMENT:
            rid = str(payload["requirement_id"])
            self.state["requirements"][rid] = {
                "domain": domain,
                "description": str(payload["description"]),
                "priority": str(payload["priority"]),
            }
        elif kind is ActionKind.ALLOCATE_CAPACITY:
            rid = str(payload["requirement_id"])
            participant = str(payload["participant"])
            key = f"{rid}:{participant}"
            self.state["allocations"][key] = {
                "domain": domain,
                "requirement_id": rid,
                "participant": participant,
                "capacity_units": payload["capacity_units"],
            }
        elif kind is ActionKind.RECORD_CONSENSUS:
            self.state["consensus"].append(
                {
                    "domain": domain,
                    "decision_id": str(payload["decision_id"]),
                    "participants": sorted(str(x) for x in payload["participants"]),
                    "outcome": str(payload["outcome"]),
                }
            )
        elif kind is ActionKind.INJECT_RESILIENCE_STRESSOR:
            self.state["stressors"].append(
                {
                    "domain": domain,
                    "stressor_id": str(payload["stressor_id"]),
                    "description": str(payload["description"]),
                    "severity": str(payload["severity"]),
                }
            )
        elif kind is ActionKind.REVIEW_READINESS:
            self.state["reviews"].append(
                {
                    "domain": domain,
                    "review_id": str(payload["review_id"]),
                    "score": float(payload["score"]),
                    "findings": [str(x) for x in payload["findings"]],
                }
            )

    def verify(self, expected: Mapping[str, Any]) -> dict[str, Any]:
        passed = self._subset(expected, self.state)
        return {
            "operation": Operation.VERIFY.value,
            "standing": Standing.ALIVE.value if passed else Standing.PARTIAL_ALIVE.value,
            "passed": passed,
            "expected": expected,
            "state_digest": self.state_digest,
        }

    @staticmethod
    def _subset(expected: Any, observed: Any) -> bool:
        if isinstance(expected, Mapping):
            return isinstance(observed, Mapping) and all(
                key in observed and PlanningGym._subset(value, observed[key]) for key, value in expected.items()
            )
        if isinstance(expected, list):
            return expected == observed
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
    def replay(cls, scenario_id: str, receipts: Iterable[Receipt]) -> "PlanningGym":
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
                    if _contains_prohibited(effect):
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
            episode_id=episode_id,
            capability=intent.capability_ref,
            payload=intent.payload,
            authority_ref=intent.authority_ref,
            principal=intent.principal,
            idempotency_key=intent.selection_digest,
        )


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
            ActionKind.PROPOSE_REQUIREMENT,
            PlanningDomain.LOGISTICS,
            {"requirement_id": "LOG-001", "description": "Maintain redundant abstract supply capacity", "priority": "high"},
            grant.principal,
            grant.authority_ref,
            ("urn:ww3gym:source:ndpp-public",),
        ),
        PlanningIntent(
            ActionKind.ALLOCATE_CAPACITY,
            PlanningDomain.LOGISTICS,
            {"requirement_id": "LOG-001", "participant": "ALLY-A", "capacity_units": 40},
            grant.principal,
            grant.authority_ref,
            ("urn:ww3gym:selection:fair-share-demo",),
        ),
        PlanningIntent(
            ActionKind.RECORD_CONSENSUS,
            PlanningDomain.STANDARDIZATION_INTEROPERABILITY,
            {"decision_id": "DEC-001", "participants": ["ALLY-A", "ALLY-B", "ALLY-C"], "outcome": "adopt-common-interface"},
            grant.principal,
            grant.authority_ref,
            ("urn:ww3gym:source:human-interoperability-public",),
        ),
        PlanningIntent(
            ActionKind.REVIEW_READINESS,
            PlanningDomain.LOGISTICS,
            {"review_id": "REV-001", "score": 0.82, "findings": ["redundancy-present", "one-capacity-gap-remains"]},
            grant.principal,
            grant.authority_ref,
            ("urn:ww3gym:review:synthetic",),
        ),
    )
    for intent in intents:
        gym.execute(intent, grant)
    verify = gym.verify({"requirements": {"LOG-001": {"domain": "logistics"}}})
    replay = PlanningGym.replay(gym.scenario_id, gym.receipts)
    return {
        "standing": Standing.ALIVE.value if verify["passed"] and replay.state_digest == gym.state_digest else Standing.PARTIAL_ALIVE.value,
        "scenario_id": gym.scenario_id,
        "receipt_count": len(gym.receipts),
        "final_state_digest": gym.state_digest,
        "replay_state_digest": replay.state_digest,
        "replay_identical": replay.state_digest == gym.state_digest,
        "verification": verify,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Governed synthetic capability-planning gym")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("catalog")
    sub.add_parser("demo")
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
    if args.command == "verify-ledger":
        try:
            receipts = PlanningGym.read_ledger(args.ledger)
            replay = PlanningGym.replay(args.scenario, receipts)
        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            print(json.dumps({"standing": Standing.BLOCKED.value, "reason": str(exc)}, sort_keys=True))
            return 2
        print(json.dumps({"standing": Standing.ALIVE.value, "receipt_count": len(receipts), "state_digest": replay.state_digest}, sort_keys=True))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

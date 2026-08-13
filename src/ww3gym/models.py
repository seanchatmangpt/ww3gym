"""Stable value objects and deterministic identity functions for ww3gym."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from enum import StrEnum
from hashlib import sha256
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


class PlannerRole(StrEnum):
    """Non-actuating roles a planner may occupy inside a synthetic episode."""

    CAPABILITY_PLANNER = "capability_planner"
    COALITION_COORDINATOR = "coalition_coordinator"
    RESILIENCE_FALSIFIER = "resilience_falsifier"
    READINESS_REVIEWER = "readiness_reviewer"


ACTION_PHASE: dict[ActionKind, PlanningPhase] = {
    ActionKind.PROPOSE_REQUIREMENT: PlanningPhase.DETERMINE_REQUIREMENTS,
    ActionKind.ALLOCATE_CAPACITY: PlanningPhase.APPORTION_TARGETS,
    ActionKind.RECORD_CONSENSUS: PlanningPhase.POLITICAL_GUIDANCE,
    ActionKind.INJECT_RESILIENCE_STRESSOR: PlanningPhase.FACILITATE_IMPLEMENTATION,
    ActionKind.REVIEW_READINESS: PlanningPhase.REVIEW_RESULTS,
}

PROHIBITED_OPERATIONAL_TERMS = (
    "weapon", "munition", "strike", "target_coordinates", "targeting",
    "fire_mission", "fire mission", "kill_chain", "kill chain", "weaponeer",
    "battle_damage", "battle damage", "attack_route", "attack route",
    "latitude", "longitude", "coordinates",
)
SAFE_POLICY_REVISION = "ww3gym.safe-scope.v1"
DFCM_DIMENSIONS = (
    "model", "planner", "tool_policy", "repair_policy", "replanning_policy",
    "verification_policy", "projection_policy", "memory_policy", "budget",
)


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def digest(value: Any) -> str:
    return sha256(canonical(value)).hexdigest()


def contains_prohibited(value: Any) -> bool:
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
        return digest({
            "action": self.action.value,
            "domain": self.domain.value,
            "payload": self.payload,
            "selection_basis_refs": self.selection_basis_refs,
        })


@dataclass(frozen=True)
class Admission:
    admitted: bool
    standing: Standing
    reason: str


@dataclass(frozen=True)
class PlannerCandidate:
    """A reversible SELECT/CONSTRUCT candidate. It carries no DO authority."""

    planner_ref: str
    role: PlannerRole
    domain: PlanningDomain
    objective: str
    observation_projection: str
    action_projection: tuple[ActionKind, ...]
    authority_ref: None = None

    @property
    def candidate_id(self) -> str:
        return digest({
            "planner_ref": self.planner_ref,
            "role": self.role.value,
            "domain": self.domain.value,
            "objective": self.objective,
            "observation_projection": self.observation_projection,
            "action_projection": [item.value for item in self.action_projection],
            "authority_ref": self.authority_ref,
        })


@dataclass(frozen=True)
class PlannerPortfolio:
    standing: Standing
    candidates: tuple[PlannerCandidate, ...]
    planner_refs: tuple[str, ...]
    dimensions: tuple[str, ...]
    reason: str

    @property
    def digest(self) -> str:
        return digest({
            "standing": self.standing.value,
            "candidate_ids": [candidate.candidate_id for candidate in self.candidates],
            "planner_refs": self.planner_refs,
            "dimensions": self.dimensions,
            "reason": self.reason,
        })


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

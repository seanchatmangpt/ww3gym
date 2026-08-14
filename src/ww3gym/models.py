"""Stable value objects, bounded public profile, and deterministic identity for ww3gym."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from enum import StrEnum
from hashlib import sha256
from typing import Any, Iterable, Mapping


class Standing(StrEnum):
    UNKNOWN="UNKNOWN"; PARTIAL_ALIVE="PARTIAL_ALIVE"; ALIVE="ALIVE"; BLOCKED="BLOCKED"
    BUILD_BROKEN="BUILD_BROKEN"; UNSUPPORTED="UNSUPPORTED"; REFUSED="REFUSED"


class Operation(StrEnum):
    DISCOVER="discover"; MATERIALIZE="materialize"; CONFIGURE="configure"; RESET="reset"; START="start"
    OBSERVE="observe"; ACT="act"; VERIFY="verify"; SCORE="score"; CHECKPOINT="checkpoint"; RESTORE="restore"; TEARDOWN="teardown"


class PlanningPhase(StrEnum):
    POLITICAL_GUIDANCE="political_guidance"; DETERMINE_REQUIREMENTS="determine_requirements"
    APPORTION_TARGETS="apportion_targets"; FACILITATE_IMPLEMENTATION="facilitate_implementation"; REVIEW_RESULTS="review_results"


class PlanningDomain(StrEnum):
    CIVIL_PREPAREDNESS="civil_preparedness"; CONSULTATION_C2="consultation_c2"; CYBER_DEFENCE="cyber_defence"
    DIGITAL_BACKBONE="digital_backbone"; DATA_GOVERNANCE="data_governance"; AI_ASSURANCE="ai_assurance"
    CLOUD_EDGE="cloud_edge"; MISSION_ASSURANCE="mission_assurance"; LOGISTICS="logistics"; MEDICAL="medical"
    ENERGY="energy"; TRANSPORT="transport"; INDUSTRIAL_CAPACITY="industrial_capacity"; INNOVATION_ADOPTION="innovation_adoption"
    RESOURCES="resources"; SCIENCE_TECHNOLOGY="science_technology"; STANDARDIZATION_INTEROPERABILITY="standardization_interoperability"
    DIGITAL_ENGINEERING="digital_engineering"; WORKFORCE="workforce"; SPACE_SERVICES="space_services"
    SUPPLY_CHAIN="supply_chain"; MODELING_SIMULATION="modeling_simulation"


class CapabilityProfile(StrEnum):
    DIGITAL_BACKBONE="digital_backbone"; ALLIANCE_DATA_SHARING="alliance_data_sharing"; DIGITAL_INTEROPERABILITY="digital_interoperability"
    DIGITAL_COHERENCE="digital_coherence"; DATA_CENTRIC_GOVERNANCE="data_centric_governance"; FEDERATED_ICAM="federated_icam"
    ZERO_TRUST="zero_trust"; POST_QUANTUM_CRYPTOGRAPHY="post_quantum_cryptography"
    MISSION_CRITICAL_SERVICE_RESILIENCE="mission_critical_service_resilience"; PACE_CONTINUITY="pace_continuity"
    SECURE_SUPPLY_CHAIN="secure_supply_chain"; CLOUD_EDGE="cloud_edge"; DIGITAL_ENGINEERING="digital_engineering"
    SOFTWARE_DEFINED_DEFENCE="software_defined_defence"; RESPONSIBLE_AI="responsible_ai"
    HUMAN_MACHINE_COLLABORATION="human_machine_collaboration"; AI_TEVV="ai_tevv"; RAPID_ADOPTION="rapid_adoption"
    OPEN_ARCHITECTURES_STANDARDS="open_architectures_standards"; DIGITAL_WORKFORCE="digital_workforce"
    CIVIL_RESILIENCE="civil_resilience"; LOGISTICS_READINESS="logistics_readiness"; MEDICAL_RESILIENCE="medical_resilience"
    ENERGY_RESILIENCE="energy_resilience"; TRANSPORT_RESILIENCE="transport_resilience"; INDUSTRIAL_SCALE="industrial_scale"
    MODELING_SIMULATION="modeling_simulation"; SPACE_SERVICE_RESILIENCE="space_service_resilience"; CYBER_DEFENCE="cyber_defence"


class ResilienceBaseline(StrEnum):
    CONTINUITY_OF_GOVERNMENT="continuity_of_government"; ENERGY="resilient_energy_supplies"
    MOVEMENT_OF_PEOPLE="uncontrolled_movement_of_people"; FOOD_WATER="food_and_water"
    MASS_CASUALTY_HEALTH="mass_casualty_and_health"; CIVIL_COMMUNICATIONS="civil_communications"; TRANSPORT="transport_systems"


class InteroperabilityDimension(StrEnum):
    TECHNICAL="technical"; PROCEDURAL="procedural"; HUMAN="human"; INFORMATION="information"


class ReadinessTier(StrEnum):
    TIER_1="tier_1_0_10_days"; TIER_2="tier_2_10_30_days"; TIER_3="tier_3_30_180_days"


class DependencyKind(StrEnum):
    DATA="data"; SERVICE="service"; RESOURCE="resource"; GOVERNANCE="governance"; STANDARD="standard"; PEOPLE="people"; SUPPLIER="supplier"


class TEVVStage(StrEnum):
    TEST="test"; EVALUATE="evaluate"; VERIFY="verify"; VALIDATE="validate"


class PlannerRole(StrEnum):
    CAPABILITY_PLANNER="capability_planner"; COALITION_COORDINATOR="coalition_coordinator"
    RESILIENCE_FALSIFIER="resilience_falsifier"; READINESS_REVIEWER="readiness_reviewer"
    LOGISTICS="logistics"; ENTERPRISE_ARCHITECT="enterprise_architect"; SRE_RECOVERY="sre_recovery"
    INNOVATION_PORTFOLIO="innovation_portfolio"; EXERCISE_CONTROLLER="exercise_controller"


class ActionKind(StrEnum):
    PROPOSE_REQUIREMENT="propose_requirement"; REGISTER_CAPABILITY_TARGET="register_capability_target"; LINK_DEPENDENCY="link_dependency"
    ALLOCATE_CAPACITY="allocate_capacity"; RECORD_CONSENSUS="record_consensus"; REGISTER_DATA_PRODUCT="register_data_product"
    ASSESS_PROFILE="assess_profile"; REGISTER_PACE_PLAN="register_pace_plan"; ASSESS_RESILIENCE_BASELINE="assess_resilience_baseline"
    RECORD_TEVV_EVIDENCE="record_tevv_evidence"; REGISTER_SUPPLY_CHAIN_RISK="register_supply_chain_risk"
    REGISTER_INNOVATION_PATH="register_innovation_path"; INJECT_RESILIENCE_STRESSOR="inject_resilience_stressor"
    RECORD_EXERCISE_OBSERVATION="record_exercise_observation"; REGISTER_LESSON="register_lesson"
    REGISTER_INVESTMENT="register_investment"; REVIEW_READINESS="review_readiness"


SAFE_POLICY_REVISION="ww3gym.safe-scope.v2"
DIGEST_ALGORITHM="sha256"
DFCM_DIMENSIONS=("model","planner","tool_policy","repair_policy","replanning_policy","verification_policy","projection_policy","memory_policy","budget")

ACTION_PHASE={
    ActionKind.PROPOSE_REQUIREMENT:PlanningPhase.DETERMINE_REQUIREMENTS,
    ActionKind.REGISTER_CAPABILITY_TARGET:PlanningPhase.APPORTION_TARGETS,
    ActionKind.LINK_DEPENDENCY:PlanningPhase.DETERMINE_REQUIREMENTS,
    ActionKind.ALLOCATE_CAPACITY:PlanningPhase.APPORTION_TARGETS,
    ActionKind.RECORD_CONSENSUS:PlanningPhase.POLITICAL_GUIDANCE,
    ActionKind.REGISTER_DATA_PRODUCT:PlanningPhase.FACILITATE_IMPLEMENTATION,
    ActionKind.ASSESS_PROFILE:PlanningPhase.REVIEW_RESULTS,
    ActionKind.REGISTER_PACE_PLAN:PlanningPhase.FACILITATE_IMPLEMENTATION,
    ActionKind.ASSESS_RESILIENCE_BASELINE:PlanningPhase.REVIEW_RESULTS,
    ActionKind.RECORD_TEVV_EVIDENCE:PlanningPhase.FACILITATE_IMPLEMENTATION,
    ActionKind.REGISTER_SUPPLY_CHAIN_RISK:PlanningPhase.DETERMINE_REQUIREMENTS,
    ActionKind.REGISTER_INNOVATION_PATH:PlanningPhase.FACILITATE_IMPLEMENTATION,
    ActionKind.INJECT_RESILIENCE_STRESSOR:PlanningPhase.FACILITATE_IMPLEMENTATION,
    ActionKind.RECORD_EXERCISE_OBSERVATION:PlanningPhase.REVIEW_RESULTS,
    ActionKind.REGISTER_LESSON:PlanningPhase.REVIEW_RESULTS,
    ActionKind.REGISTER_INVESTMENT:PlanningPhase.FACILITATE_IMPLEMENTATION,
    ActionKind.REVIEW_READINESS:PlanningPhase.REVIEW_RESULTS,
}

PUBLIC_SOURCE_URLS={
    "alliance_digital_strategy":"https://www.nato.int/en/about-us/official-texts-and-resources/official-texts/2026/01/13/alliance-digital-strategy",
    "dtis_2":"https://www.nato.int/en/about-us/official-texts-and-resources/official-texts/2026/05/26/natos-digital-transformation-implementation-strategy",
    "data_strategy":"https://www.nato.int/en/about-us/official-texts-and-resources/official-texts/2025/05/05/data-strategy-for-the-alliance",
    "digital_backbone":"https://www.nato.int/en/about-us/official-texts-and-resources/official-texts/2024/12/13/nato-digital-backbone",
    "rapid_adoption":"https://www.nato.int/en/about-us/official-texts-and-resources/official-texts/2025/06/25/summary-of-natos-rapid-adoption-action-plan",
    "industry_strategy":"https://www.nato.int/en/about-us/official-texts-and-resources/official-texts/2026/07/08/strategy-for-industry-nato-cooperation",
    "innovation_scaleup":"https://www.nato.int/en/about-us/official-texts-and-resources/official-texts/2026/07/08/nato-innovation-scale-up-package",
    "resilience":"https://www.nato.int/en/what-we-do/deterrence-and-defence/resilience-civil-preparedness-and-article-3",
    "interoperability":"https://www.nato.int/en/what-we-do/deterrence-and-defence/interoperability-connecting-forces",
    "logistics_readiness":"https://www.nato.int/en/news-and-events/articles/news/2026/04/28/nato-logistics-directors-meet-to-further-strengthen-logistics-readiness",
    "force_model":"https://www.nato.int/en/what-we-do/deterrence-and-defence/nato-force-model",
    "ai_responsibility":"https://www.nato.int/en/news-and-events/articles/news/2022/10/13/nato-allies-take-further-steps-towards-responsible-use-of-ai-data-autonomy-and-digital-transformation",
    "ndpp":"https://www.nato.int/en/what-we-do/introduction-to-nato/nato-defence-planning-process",
}
PROFILE_SOURCE_REFS={
    CapabilityProfile.DIGITAL_BACKBONE:"digital_backbone", CapabilityProfile.ALLIANCE_DATA_SHARING:"dtis_2",
    CapabilityProfile.DIGITAL_INTEROPERABILITY:"dtis_2", CapabilityProfile.DIGITAL_COHERENCE:"dtis_2",
    CapabilityProfile.DATA_CENTRIC_GOVERNANCE:"data_strategy", CapabilityProfile.FEDERATED_ICAM:"alliance_digital_strategy",
    CapabilityProfile.ZERO_TRUST:"alliance_digital_strategy", CapabilityProfile.POST_QUANTUM_CRYPTOGRAPHY:"alliance_digital_strategy",
    CapabilityProfile.MISSION_CRITICAL_SERVICE_RESILIENCE:"alliance_digital_strategy", CapabilityProfile.PACE_CONTINUITY:"alliance_digital_strategy",
    CapabilityProfile.SECURE_SUPPLY_CHAIN:"alliance_digital_strategy", CapabilityProfile.CLOUD_EDGE:"digital_backbone",
    CapabilityProfile.DIGITAL_ENGINEERING:"alliance_digital_strategy", CapabilityProfile.SOFTWARE_DEFINED_DEFENCE:"alliance_digital_strategy",
    CapabilityProfile.RESPONSIBLE_AI:"ai_responsibility", CapabilityProfile.HUMAN_MACHINE_COLLABORATION:"dtis_2",
    CapabilityProfile.AI_TEVV:"rapid_adoption", CapabilityProfile.RAPID_ADOPTION:"rapid_adoption",
    CapabilityProfile.OPEN_ARCHITECTURES_STANDARDS:"industry_strategy", CapabilityProfile.DIGITAL_WORKFORCE:"alliance_digital_strategy",
    CapabilityProfile.CIVIL_RESILIENCE:"resilience", CapabilityProfile.LOGISTICS_READINESS:"logistics_readiness",
    CapabilityProfile.MEDICAL_RESILIENCE:"resilience", CapabilityProfile.ENERGY_RESILIENCE:"resilience",
    CapabilityProfile.TRANSPORT_RESILIENCE:"resilience", CapabilityProfile.INDUSTRIAL_SCALE:"innovation_scaleup",
    CapabilityProfile.MODELING_SIMULATION:"rapid_adoption", CapabilityProfile.SPACE_SERVICE_RESILIENCE:"alliance_digital_strategy",
    CapabilityProfile.CYBER_DEFENCE:"alliance_digital_strategy",
}

REQUIRED_FIELDS={
    ActionKind.PROPOSE_REQUIREMENT:("requirement_id","description","priority"),
    ActionKind.REGISTER_CAPABILITY_TARGET:("target_id","profile","desired_score","owner"),
    ActionKind.LINK_DEPENDENCY:("from_id","to_id","kind"),
    ActionKind.ALLOCATE_CAPACITY:("requirement_id","participant","capacity_units"),
    ActionKind.RECORD_CONSENSUS:("decision_id","participants","outcome"),
    ActionKind.REGISTER_DATA_PRODUCT:("data_product_id","owner","classification","metadata","access_policy","schema","quality_score"),
    ActionKind.ASSESS_PROFILE:("profile","score","evidence_refs"), ActionKind.REGISTER_PACE_PLAN:("service_id","primary","alternate","contingency","emergency"),
    ActionKind.ASSESS_RESILIENCE_BASELINE:("baseline","score","evidence_refs"),
    ActionKind.RECORD_TEVV_EVIDENCE:("evidence_id","profile","stages","result","evidence_refs"),
    ActionKind.REGISTER_SUPPLY_CHAIN_RISK:("risk_id","supplier_class","severity","mitigation"),
    ActionKind.REGISTER_INNOVATION_PATH:("path_id","profile","months_to_adoption","evidence_refs"),
    ActionKind.INJECT_RESILIENCE_STRESSOR:("stressor_id","description","severity"),
    ActionKind.RECORD_EXERCISE_OBSERVATION:("observation_id","description","evidence_refs"),
    ActionKind.REGISTER_LESSON:("lesson_id","observation_id","recommendation"),
    ActionKind.REGISTER_INVESTMENT:("investment_id","profile","abstract_units","rationale"),
    ActionKind.REVIEW_READINESS:("review_id","score","findings","tier"),
}

FORBIDDEN_KEYS={"target_coordinates","latitude","longitude","weapon_system","weapon_type","munition_type","munition_selection","strike_sequence","attack_route","fire_mission","weaponeering","battle_damage_assessment","unit_position","force_movement","deployment_route","real_world_operational_location"}
PROHIBITED_OPERATIONAL_TERMS=("target coordinates","targeting package","weapon employment","munition selection","strike sequencing","fire mission","kill chain","weaponeer","battle damage assessment","attack route","unit position","force movement")


def canonical(value:Any)->bytes:return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def digest(value:Any)->str:return sha256(canonical(value)).hexdigest()

def contains_prohibited(value:Any)->bool:
    keys:set[str]=set(); texts:list[str]=[]
    def walk(node:Any)->None:
        if isinstance(node,Mapping):
            for key,item in node.items(): keys.add(str(key).lower()); texts.append(str(key)); walk(item)
        elif isinstance(node,(list,tuple,set)):
            for item in node: walk(item)
        elif isinstance(node,str): texts.append(node)
    walk(value)
    return bool(keys & FORBIDDEN_KEYS) or any(term in "\n".join(texts).lower() for term in PROHIBITED_OPERATIONAL_TERMS)


def score_ok(value:Any)->bool:return not isinstance(value,bool) and isinstance(value,(int,float)) and 0<=float(value)<=1


@dataclass(frozen=True)
class AuthorityGrant:
    principal:str; authority_ref:str; scopes:tuple[ActionKind,...]; policy_revision:str=SAFE_POLICY_REVISION; domains:tuple[PlanningDomain,...]=tuple(PlanningDomain)
    def admits(self,intent:"PlanningIntent")->bool:
        return self.principal==intent.principal and self.authority_ref==intent.authority_ref and intent.action in self.scopes and intent.domain in self.domains and self.policy_revision==SAFE_POLICY_REVISION


@dataclass(frozen=True)
class PlanningIntent:
    action:ActionKind; domain:PlanningDomain; payload:dict[str,Any]; principal:str; authority_ref:str; selection_basis_refs:tuple[str,...]=()
    @property
    def capability_ref(self)->str:return f"urn:ww3gym:capability:{self.action.value}"
    @property
    def selection_digest(self)->str:return digest({"action":self.action.value,"domain":self.domain.value,"payload":self.payload,"selection_basis_refs":self.selection_basis_refs})


@dataclass(frozen=True)
class Admission:
    admitted:bool; standing:Standing; reason:str


@dataclass(frozen=True)
class PlannerCandidate:
    """Reversible SELECT/CONSTRUCT candidate; intentionally carries no authority."""
    planner_ref:str; role:PlannerRole; domain:PlanningDomain; objective:str; observation_projection:str; action_projection:tuple[ActionKind,...]; authority_ref:None=None
    @property
    def candidate_id(self)->str:return digest({"planner_ref":self.planner_ref,"role":self.role.value,"domain":self.domain.value,"objective":self.objective,"observation_projection":self.observation_projection,"action_projection":[x.value for x in self.action_projection],"authority_ref":self.authority_ref})


@dataclass(frozen=True)
class PlannerPortfolio:
    standing:Standing; candidates:tuple[PlannerCandidate,...]; planner_refs:tuple[str,...]; dimensions:tuple[str,...]; reason:str
    @property
    def digest(self)->str:return digest({"standing":self.standing.value,"candidate_ids":[x.candidate_id for x in self.candidates],"planner_refs":self.planner_refs,"dimensions":self.dimensions,"reason":self.reason})


@dataclass(frozen=True)
class PlannerEvaluation:
    planner_ref:str; role:PlannerRole; domains:tuple[PlanningDomain,...]; metrics:dict[str,float]; evidence_refs:tuple[str,...]=()


@dataclass(frozen=True)
class Receipt:
    receipt_id:str; episode_id:str; operation:str; standing:str; subject_ref:str; capability_ref:str; authority_ref:str; principal:str
    policy_revision:str; intended_effects:tuple[dict[str,Any],...]; pre_state_digest:str; post_state_digest:str; world_changed:bool
    verified:bool|None; selection_digest:str; selection_basis_refs:tuple[str,...]; parent_receipt_ids:tuple[str,...]; reason:str; digest_algorithm:str=DIGEST_ALGORITHM
    def as_dict(self)->dict[str,Any]:return asdict(self)
    def identity(self)->dict[str,Any]:
        value=self.as_dict(); value.pop("receipt_id"); return value
    def recompute_id(self)->str:return digest(self.identity())
    @classmethod
    def from_dict(cls,value:Mapping[str,Any])->"Receipt":
        data=dict(value); data.setdefault("digest_algorithm",DIGEST_ALGORITHM)
        for name in ("intended_effects","selection_basis_refs","parent_receipt_ids"):data[name]=tuple(data.get(name,()))
        return cls(**data)

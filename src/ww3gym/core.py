"""Exclusive local DO kernel: admit -> construct -> mutate -> receipt -> replay."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping

from .models import (
    ACTION_PHASE, DIGEST_ALGORITHM, REQUIRED_FIELDS, SAFE_POLICY_REVISION, ActionKind, Admission,
    AuthorityGrant, CapabilityProfile, DependencyKind, Operation, PlanningIntent, PlanningPhase,
    ReadinessTier, Receipt, ResilienceBaseline, Standing, TEVVStage, contains_prohibited, digest, score_ok,
)

STATE_BUCKETS={
    ActionKind.PROPOSE_REQUIREMENT:("requirements","requirement_id"), ActionKind.REGISTER_CAPABILITY_TARGET:("capability_targets","target_id"),
    ActionKind.REGISTER_DATA_PRODUCT:("data_products","data_product_id"), ActionKind.REGISTER_PACE_PLAN:("pace_plans","service_id"),
    ActionKind.RECORD_TEVV_EVIDENCE:("tevv_evidence","evidence_id"), ActionKind.REGISTER_SUPPLY_CHAIN_RISK:("supply_chain_risks","risk_id"),
    ActionKind.REGISTER_INNOVATION_PATH:("innovation_paths","path_id"), ActionKind.INJECT_RESILIENCE_STRESSOR:("stressors","stressor_id"),
    ActionKind.RECORD_EXERCISE_OBSERVATION:("observations","observation_id"), ActionKind.REGISTER_LESSON:("lessons","lesson_id"),
    ActionKind.REGISTER_INVESTMENT:("investments","investment_id"), ActionKind.REVIEW_READINESS:("readiness_reviews","review_id"),
}


@dataclass
class CorePlanningGym:
    scenario_id:str
    state:dict[str,Any]=field(init=False)
    receipts:list[Receipt]=field(default_factory=list)

    def __post_init__(self)->None:
        if not self.scenario_id.startswith("SYNTHETIC-"):raise ValueError("REFUSED:SCENARIO_MUST_BE_SYNTHETIC")
        self.state={
            "scenario_id":self.scenario_id,"phase":PlanningPhase.POLITICAL_GUIDANCE.value,
            "requirements":{},"capability_targets":{},"dependencies":[],"allocations":{},"consensus":{},
            "data_products":{},"profile_assessments":{},"pace_plans":{},"resilience_baselines":{},"tevv_evidence":{},
            "supply_chain_risks":{},"innovation_paths":{},"stressors":{},"observations":{},"lessons":{},
            "investments":{},"readiness_reviews":{},
        }

    @property
    def state_digest(self)->str:return digest(self.state)

    def observe(self)->dict[str,Any]:
        return {"operation":Operation.OBSERVE.value,"state":json.loads(json.dumps(self.state)),"state_digest":self.state_digest}

    def admit(self,intent:PlanningIntent,grant:AuthorityGrant|None)->Admission:
        if contains_prohibited({"action":intent.action.value,"domain":intent.domain.value,"payload":intent.payload}):
            return Admission(False,Standing.REFUSED,"REFUSED:OUT_OF_SCOPE_OPERATIONAL_PLANNING")
        if grant is None:return Admission(False,Standing.REFUSED,"REFUSED:AUTHORITY_REQUIRED")
        if not grant.admits(intent):return Admission(False,Standing.REFUSED,"REFUSED:AUTHORITY_SCOPE_MISMATCH")
        missing=[name for name in REQUIRED_FIELDS[intent.action] if name not in intent.payload]
        if missing:return Admission(False,Standing.REFUSED,f"REFUSED:MISSING_FIELDS:{','.join(missing)}")
        try:self._validate_payload(intent.action,intent.payload)
        except (ValueError,TypeError) as exc:return Admission(False,Standing.REFUSED,f"REFUSED:INVALID_PAYLOAD:{exc}")
        return Admission(True,Standing.ALIVE,"ADMITTED:SAFE_SYNTHETIC_CAPABILITY_PLANNING")

    @staticmethod
    def _validate_payload(action:ActionKind,p:Mapping[str,Any])->None:
        if action in {ActionKind.REGISTER_CAPABILITY_TARGET,ActionKind.ASSESS_PROFILE}:CapabilityProfile(str(p["profile"]))
        if action in {ActionKind.REGISTER_CAPABILITY_TARGET,ActionKind.ASSESS_PROFILE,ActionKind.ASSESS_RESILIENCE_BASELINE,ActionKind.REVIEW_READINESS}:
            field_name="desired_score" if action is ActionKind.REGISTER_CAPABILITY_TARGET else "score"
            if not score_ok(p[field_name]):raise ValueError(f"{field_name}_OUT_OF_RANGE")
        if action is ActionKind.ASSESS_RESILIENCE_BASELINE:ResilienceBaseline(str(p["baseline"]))
        if action is ActionKind.LINK_DEPENDENCY:
            DependencyKind(str(p["kind"]))
            if str(p["from_id"])==str(p["to_id"]):raise ValueError("SELF_DEPENDENCY")
        if action is ActionKind.ALLOCATE_CAPACITY:
            units=p["capacity_units"]
            if isinstance(units,bool) or not isinstance(units,(int,float)) or units<0:raise ValueError("INVALID_CAPACITY_UNITS")
        if action is ActionKind.REGISTER_DATA_PRODUCT and not score_ok(p["quality_score"]):raise ValueError("QUALITY_SCORE_OUT_OF_RANGE")
        if action is ActionKind.REGISTER_PACE_PLAN and len({str(p[x]) for x in ("primary","alternate","contingency","emergency")})!=4:raise ValueError("PACE_MODES_MUST_BE_DISTINCT")
        if action is ActionKind.RECORD_TEVV_EVIDENCE:
            CapabilityProfile(str(p["profile"])); stages={TEVVStage(str(x)).value for x in p["stages"]}
            if not stages:raise ValueError("TEVV_STAGE_REQUIRED")
        if action is ActionKind.REGISTER_INNOVATION_PATH:
            CapabilityProfile(str(p["profile"])); months=p["months_to_adoption"]
            if isinstance(months,bool) or not isinstance(months,(int,float)) or months<0:raise ValueError("INVALID_ADOPTION_MONTHS")
        if action is ActionKind.REGISTER_INVESTMENT:
            CapabilityProfile(str(p["profile"]))
            if float(p["abstract_units"])<0:raise ValueError("INVALID_INVESTMENT_UNITS")
        if action is ActionKind.REVIEW_READINESS:ReadinessTier(str(p["tier"]))

    def construct(self,intent:PlanningIntent)->dict[str,Any]:
        """Build a reversible candidate effect. This function has no DO authority."""
        return {"kind":intent.action.value,"domain":intent.domain.value,"phase":ACTION_PHASE[intent.action].value,"payload":json.loads(json.dumps(intent.payload,sort_keys=True))}

    def execute(self,intent:PlanningIntent,grant:AuthorityGrant|None)->Receipt:
        pre=self.state_digest; admission=self.admit(intent,grant); parents=(self.receipts[-1].receipt_id,) if self.receipts else (); effects:tuple[dict[str,Any],...]=()
        if admission.admitted:
            effect=self.construct(intent); self._apply_effect(effect); effects=(effect,)
        post=self.state_digest
        receipt=self._mint_receipt(intent,admission.standing,admission.reason,effects,pre,post,pre!=post,parents)
        self.receipts.append(receipt); return receipt

    def _mint_receipt(self,intent:PlanningIntent,standing:Standing,reason:str,effects:tuple[dict[str,Any],...],pre:str,post:str,changed:bool,parents:tuple[str,...])->Receipt:
        values=dict(
            episode_id=self.scenario_id,operation=Operation.ACT.value,standing=standing.value,subject_ref=f"urn:ww3gym:scenario:{self.scenario_id}",
            capability_ref=intent.capability_ref,authority_ref=intent.authority_ref,principal=intent.principal,policy_revision=SAFE_POLICY_REVISION,
            intended_effects=effects,pre_state_digest=pre,post_state_digest=post,world_changed=changed,verified=None,
            selection_digest=intent.selection_digest,selection_basis_refs=intent.selection_basis_refs,parent_receipt_ids=parents,reason=reason,digest_algorithm=DIGEST_ALGORITHM,
        )
        return Receipt(receipt_id=digest(values),**values)

    def _apply_effect(self,effect:Mapping[str,Any])->None:
        action=ActionKind(str(effect["kind"])); payload=dict(effect["payload"]); domain=str(effect["domain"]); self.state["phase"]=str(effect["phase"])
        record={"domain":domain,**json.loads(json.dumps(payload,sort_keys=True))}
        if action in STATE_BUCKETS:
            bucket,key=STATE_BUCKETS[action]; self.state[bucket][str(payload[key])]=record
        elif action is ActionKind.LINK_DEPENDENCY:
            self.state["dependencies"].append(record); self.state["dependencies"].sort(key=lambda x:(str(x["from_id"]),str(x["to_id"]),str(x["kind"])))
        elif action is ActionKind.ALLOCATE_CAPACITY:self.state["allocations"][f"{payload['requirement_id']}:{payload['participant']}"]=record
        elif action is ActionKind.RECORD_CONSENSUS:
            record["participants"]=sorted(str(x) for x in payload["participants"]); self.state["consensus"][str(payload["decision_id"])]=record
        elif action is ActionKind.ASSESS_PROFILE:self.state["profile_assessments"][str(payload["profile"])]=record
        elif action is ActionKind.ASSESS_RESILIENCE_BASELINE:self.state["resilience_baselines"][str(payload["baseline"])]=record
        else:raise ValueError(f"BLOCKED:UNHANDLED_ACTION:{action.value}")

    def verify(self,expected:Mapping[str,Any])->dict[str,Any]:
        passed=self._subset(expected,self.state)
        return {"operation":Operation.VERIFY.value,"standing":Standing.ALIVE.value if passed else Standing.PARTIAL_ALIVE.value,"passed":passed,"expected":expected,"state_digest":self.state_digest}

    @staticmethod
    def _subset(expected:Any,observed:Any)->bool:
        if isinstance(expected,Mapping):return isinstance(observed,Mapping) and all(k in observed and CorePlanningGym._subset(v,observed[k]) for k,v in expected.items())
        return expected==observed

    def scorecard_2030(self)->dict[str,Any]:
        from .models import CapabilityProfile,ResilienceBaseline
        profiles=set(self.state["profile_assessments"]); baselines=set(self.state["resilience_baselines"])
        rapid=[x for x in self.state["innovation_paths"].values() if x.get("profile")==CapabilityProfile.RAPID_ADOPTION.value]
        pc=len(profiles)/len(CapabilityProfile); bc=len(baselines)/len(ResilienceBaseline)
        evidence=bool(self.state["pace_plans"] and self.state["tevv_evidence"] and self.state["readiness_reviews"] and rapid)
        return {"operation":Operation.SCORE.value,"standing":Standing.ALIVE.value,
            "profile_coverage_standing":Standing.ALIVE.value if pc==1 and bc==1 and evidence else Standing.PARTIAL_ALIVE.value,
            "profile_count":len(profiles),"profile_total":len(CapabilityProfile),"profile_coverage":pc,
            "resilience_baseline_count":len(baselines),"resilience_baseline_total":len(ResilienceBaseline),"resilience_baseline_coverage":bc,
            "pace_plan_count":len(self.state["pace_plans"]),"tevv_record_count":len(self.state["tevv_evidence"]),
            "rapid_adoption_within_24_months":any(float(x["months_to_adoption"])<=24 for x in rapid),"readiness_review_count":len(self.state["readiness_reviews"]),
            "disclaimer":"Public-profile exercise coverage only; not NATO certification, operational readiness, or authorization."}

    def dependency_analysis(self)->dict[str,Any]:
        graph:dict[str,set[str]]={}
        for edge in self.state["dependencies"]:graph.setdefault(str(edge["from_id"]),set()).add(str(edge["to_id"]));graph.setdefault(str(edge["to_id"]),set())
        index=0; stack:list[str]=[]; indices:dict[str,int]={}; low:dict[str,int]={}; active:set[str]=set(); comps:list[list[str]]=[]
        def strong(v:str)->None:
            nonlocal index
            indices[v]=low[v]=index;index+=1;stack.append(v);active.add(v)
            for w in sorted(graph[v]):
                if w not in indices:strong(w);low[v]=min(low[v],low[w])
                elif w in active:low[v]=min(low[v],indices[w])
            if low[v]==indices[v]:
                comp=[]
                while True:
                    w=stack.pop();active.remove(w);comp.append(w)
                    if w==v:break
                comps.append(sorted(comp))
        for node in sorted(graph):
            if node not in indices:strong(node)
        indegree={n:0 for n in graph}
        for targets in graph.values():
            for n in targets:indegree[n]+=1
        centrality={n:len(graph[n])+indegree[n] for n in graph}; top=max(centrality.values(),default=0)
        return {"standing":Standing.ALIVE.value,"node_count":len(graph),"edge_count":len(self.state["dependencies"]),"strongly_connected_components":sorted(comps),"cycles":sorted(c for c in comps if len(c)>1),"critical_nodes":sorted(n for n,d in centrality.items() if d==top and d>0)}

    def write_ledger(self,path:Path)->None:path.parent.mkdir(parents=True,exist_ok=True);path.write_text("".join(json.dumps(r.as_dict(),sort_keys=True)+"\n" for r in self.receipts),encoding="utf-8")
    @classmethod
    def read_ledger(cls,path:Path)->list[Receipt]:return [] if not path.exists() else [Receipt.from_dict(json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line]

    @classmethod
    def replay(cls,scenario_id:str,receipts:Iterable[Receipt])->"CorePlanningGym":
        gym=cls(scenario_id); previous:str|None=None
        for receipt in receipts:
            if receipt.episode_id!=scenario_id:raise ValueError("BLOCKED:REPLAY_EPISODE_MISMATCH")
            if receipt.digest_algorithm!=DIGEST_ALGORITHM:raise ValueError("BLOCKED:REPLAY_DIGEST_ALGORITHM_MISMATCH")
            if receipt.recompute_id()!=receipt.receipt_id:raise ValueError("BLOCKED:REPLAY_RECEIPT_ID_MISMATCH")
            if receipt.parent_receipt_ids!=((previous,) if previous else ()):raise ValueError("BLOCKED:REPLAY_PARENT_CHAIN_MISMATCH")
            if gym.state_digest!=receipt.pre_state_digest:raise ValueError("BLOCKED:REPLAY_PRE_STATE_DIGEST_MISMATCH")
            if receipt.standing==Standing.ALIVE.value:
                for effect in receipt.intended_effects:
                    if contains_prohibited(effect):raise ValueError("REFUSED:OUT_OF_SCOPE_OPERATIONAL_PLANNING")
                    gym._apply_effect(effect)
            elif receipt.intended_effects:raise ValueError("BLOCKED:REFUSED_RECEIPT_HAS_EFFECTS")
            if gym.state_digest!=receipt.post_state_digest:raise ValueError("BLOCKED:REPLAY_POST_STATE_DIGEST_MISMATCH")
            if receipt.world_changed!=(receipt.pre_state_digest!=receipt.post_state_digest):raise ValueError("BLOCKED:REPLAY_WORLD_CHANGED_MISMATCH")
            gym.receipts.append(receipt);previous=receipt.receipt_id
        return gym

    def what_if(self,intent:PlanningIntent,grant:AuthorityGrant)->dict[str,Any]:
        branch=self.replay(self.scenario_id,self.receipts);receipt=branch.execute(intent,grant)
        return {"standing":receipt.standing,"base_state_digest":self.state_digest,"branch_state_digest":branch.state_digest,"base_unchanged":True,"branch_changed":self.state_digest!=branch.state_digest,"receipt":receipt.as_dict()}

    @staticmethod
    def to_gymact_intent(intent:PlanningIntent,episode_id:str)->Any:
        """Late-bound bridge; constructing a GymAct intent never grants authority."""
        try:from gymact.models import ActuationIntent  # type: ignore
        except ImportError as exc:raise RuntimeError("UNSUPPORTED:GYMACT_NOT_INSTALLED") from exc
        return ActuationIntent(episode_id=episode_id,capability=intent.capability_ref,payload=intent.payload,authority_ref=intent.authority_ref,principal=intent.principal,idempotency_key=intent.selection_digest)

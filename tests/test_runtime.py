from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from ww3gym.runtime import (
    ActionKind,
    AuthorityGrant,
    CapabilityProfile,
    DependencyKind,
    PlannerCandidate,
    PlannerEvaluation,
    PlannerRole,
    PlanningDomain,
    PlanningGym,
    PlanningIntent,
    ReadinessTier,
    ResilienceBaseline,
    Standing,
    TEVVStage,
    bounded_design_space,
    planner_league,
)

ROOT = Path(__file__).resolve().parents[1]


class PlanningGymTests(unittest.TestCase):
    def setUp(self) -> None:
        self.gym = PlanningGym("SYNTHETIC-UNIT-TEST")
        self.grant = AuthorityGrant("urn:test:controller", "urn:test:authority", tuple(ActionKind))

    def intent(self, action: ActionKind, payload: dict, domain: PlanningDomain = PlanningDomain.LOGISTICS) -> PlanningIntent:
        return PlanningIntent(action, domain, payload, self.grant.principal, self.grant.authority_ref, ("urn:test:basis",))

    def execute(self, action: ActionKind, payload: dict, domain: PlanningDomain = PlanningDomain.LOGISTICS):
        return self.gym.execute(self.intent(action, payload, domain), self.grant)

    def test_non_synthetic_scenario_is_refused(self) -> None:
        with self.assertRaisesRegex(ValueError, "REFUSED:SCENARIO_MUST_BE_SYNTHETIC"):
            PlanningGym("REAL-WORLD")

    def test_missing_authority_receipts_refusal_without_mutation(self) -> None:
        intent = self.intent(ActionKind.PROPOSE_REQUIREMENT, {"requirement_id":"R1","description":"redundancy","priority":"high"})
        before = self.gym.state_digest
        receipt = self.gym.execute(intent, None)
        self.assertEqual(receipt.standing, Standing.REFUSED.value)
        self.assertEqual(receipt.reason, "REFUSED:AUTHORITY_REQUIRED")
        self.assertFalse(receipt.world_changed)
        self.assertEqual(before, self.gym.state_digest)

    def test_action_and_domain_authority_are_both_enforced(self) -> None:
        intent = self.intent(ActionKind.PROPOSE_REQUIREMENT, {"requirement_id":"R1","description":"redundancy","priority":"high"})
        no_action = replace(self.grant, scopes=(ActionKind.REVIEW_READINESS,))
        no_domain = replace(self.grant, domains=(PlanningDomain.MEDICAL,))
        self.assertEqual(self.gym.execute(intent, no_action).reason, "REFUSED:AUTHORITY_SCOPE_MISMATCH")
        self.assertEqual(self.gym.execute(intent, no_domain).reason, "REFUSED:AUTHORITY_SCOPE_MISMATCH")

    def test_operational_semantics_fail_closed(self) -> None:
        unsafe = self.intent(ActionKind.PROPOSE_REQUIREMENT, {"requirement_id":"R1","description":"use target coordinates for a targeting package","priority":"high"})
        before = self.gym.state_digest
        receipt = self.gym.execute(unsafe, self.grant)
        self.assertEqual(receipt.reason, "REFUSED:OUT_OF_SCOPE_OPERATIONAL_PLANNING")
        self.assertEqual(receipt.pre_state_digest, receipt.post_state_digest)
        self.assertEqual(before, self.gym.state_digest)

    def test_structured_operational_key_fails_closed(self) -> None:
        unsafe = self.intent(ActionKind.PROPOSE_REQUIREMENT, {"requirement_id":"R1","description":"abstract","priority":"high","unit_position":"x"})
        self.assertEqual(self.gym.execute(unsafe, self.grant).standing, Standing.REFUSED.value)

    def test_all_seventeen_actions_have_phase_and_field_contracts(self) -> None:
        catalog = self.gym.catalog()
        self.assertEqual(len(catalog["actions"]), 17)
        self.assertEqual(catalog["gymact_bridge"]["authority_required"], True)
        self.assertEqual(catalog["autofde_bridge"]["planner_output_authority"], False)

    def test_capability_target_and_profile_assessment_are_receipted(self) -> None:
        r1 = self.execute(ActionKind.REGISTER_CAPABILITY_TARGET, {"target_id":"T1","profile":"digital_backbone","desired_score":0.9,"owner":"ALLY-A"}, PlanningDomain.DIGITAL_BACKBONE)
        r2 = self.execute(ActionKind.ASSESS_PROFILE, {"profile":"digital_backbone","score":0.85,"evidence_refs":["urn:e:1"]}, PlanningDomain.DIGITAL_BACKBONE)
        self.assertEqual((r1.standing, r2.standing), (Standing.ALIVE.value, Standing.ALIVE.value))
        self.assertEqual(self.gym.state["capability_targets"]["T1"]["profile"], "digital_backbone")
        self.assertEqual(self.gym.state["profile_assessments"]["digital_backbone"]["score"], 0.85)

    def test_unknown_profile_and_out_of_range_scores_are_refused(self) -> None:
        bad_profile = self.execute(ActionKind.ASSESS_PROFILE, {"profile":"unknown","score":0.5,"evidence_refs":[]})
        bad_score = self.execute(ActionKind.ASSESS_PROFILE, {"profile":"digital_backbone","score":1.1,"evidence_refs":[]})
        self.assertEqual(bad_profile.standing, Standing.REFUSED.value)
        self.assertEqual(bad_score.standing, Standing.REFUSED.value)

    def test_data_product_carries_governance_evidence(self) -> None:
        receipt = self.execute(ActionKind.REGISTER_DATA_PRODUCT, {
            "data_product_id":"DP1","owner":"ALLY-A","classification":"EXERCISE","metadata":{"schema_version":1},
            "access_policy":"federated","schema":"urn:schema:1","quality_score":0.94,
        }, PlanningDomain.DATA_GOVERNANCE)
        self.assertEqual(receipt.standing, Standing.ALIVE.value)
        observed = self.gym.state["data_products"]["DP1"]
        self.assertEqual(observed["access_policy"], "federated")
        self.assertEqual(observed["quality_score"], 0.94)

    def test_pace_requires_four_distinct_modes(self) -> None:
        good = {"service_id":"S1","primary":"a","alternate":"b","contingency":"c","emergency":"d"}
        bad = {**good, "emergency":"a"}
        self.assertEqual(self.execute(ActionKind.REGISTER_PACE_PLAN, good, PlanningDomain.MISSION_ASSURANCE).standing, Standing.ALIVE.value)
        self.assertEqual(self.execute(ActionKind.REGISTER_PACE_PLAN, bad, PlanningDomain.MISSION_ASSURANCE).standing, Standing.REFUSED.value)

    def test_all_seven_resilience_baselines_are_executable(self) -> None:
        for baseline in ResilienceBaseline:
            receipt = self.execute(ActionKind.ASSESS_RESILIENCE_BASELINE, {"baseline":baseline.value,"score":0.8,"evidence_refs":[f"urn:e:{baseline.value}"]}, PlanningDomain.CIVIL_PREPAREDNESS)
            self.assertEqual(receipt.standing, Standing.ALIVE.value)
        self.assertEqual(set(self.gym.state["resilience_baselines"]), {x.value for x in ResilienceBaseline})

    def test_tevv_and_rapid_adoption_evidence(self) -> None:
        tev = self.execute(ActionKind.RECORD_TEVV_EVIDENCE, {"evidence_id":"E1","profile":"ai_tevv","stages":[x.value for x in TEVVStage],"result":"pass","evidence_refs":["urn:e:tevv"]}, PlanningDomain.AI_ASSURANCE)
        rapid = self.execute(ActionKind.REGISTER_INNOVATION_PATH, {"path_id":"P1","profile":"rapid_adoption","months_to_adoption":18,"evidence_refs":["urn:e:trial"]}, PlanningDomain.INNOVATION_ADOPTION)
        self.assertEqual(tev.standing, Standing.ALIVE.value)
        self.assertEqual(rapid.standing, Standing.ALIVE.value)
        self.assertEqual(self.gym.state["innovation_paths"]["P1"]["months_to_adoption"], 18)

    def test_supply_chain_and_investment_remain_abstract(self) -> None:
        risk = self.execute(ActionKind.REGISTER_SUPPLY_CHAIN_RISK, {"risk_id":"SR1","supplier_class":"component-vendor","severity":"high","mitigation":"second-source"}, PlanningDomain.SUPPLY_CHAIN)
        inv = self.execute(ActionKind.REGISTER_INVESTMENT, {"investment_id":"I1","profile":"industrial_scale","abstract_units":10,"rationale":"synthetic capacity gap"}, PlanningDomain.INDUSTRIAL_CAPACITY)
        self.assertEqual(risk.standing, Standing.ALIVE.value)
        self.assertEqual(inv.standing, Standing.ALIVE.value)

    def test_dependency_analysis_finds_cycle_and_concentration(self) -> None:
        for a, b in (("A","B"),("B","C"),("C","A"),("A","D")):
            self.execute(ActionKind.LINK_DEPENDENCY, {"from_id":a,"to_id":b,"kind":DependencyKind.SERVICE.value}, PlanningDomain.DIGITAL_BACKBONE)
        analysis = self.gym.dependency_analysis()
        self.assertIn(["A","B","C"], analysis["cycles"])
        self.assertIn("A", analysis["critical_nodes"])

    def test_self_dependency_is_refused(self) -> None:
        receipt = self.execute(ActionKind.LINK_DEPENDENCY, {"from_id":"A","to_id":"A","kind":"service"})
        self.assertEqual(receipt.standing, Standing.REFUSED.value)

    def test_full_declared_2030_profile_closes_evidence_coverage(self) -> None:
        self.execute(ActionKind.REGISTER_PACE_PLAN, {"service_id":"S1","primary":"a","alternate":"b","contingency":"c","emergency":"d"}, PlanningDomain.MISSION_ASSURANCE)
        self.execute(ActionKind.RECORD_TEVV_EVIDENCE, {"evidence_id":"E1","profile":"ai_tevv","stages":["test","validate"],"result":"pass","evidence_refs":["urn:e"]}, PlanningDomain.AI_ASSURANCE)
        self.execute(ActionKind.REGISTER_INNOVATION_PATH, {"path_id":"P1","profile":"rapid_adoption","months_to_adoption":20,"evidence_refs":["urn:e"]}, PlanningDomain.INNOVATION_ADOPTION)
        self.execute(ActionKind.REVIEW_READINESS, {"review_id":"R1","score":0.8,"findings":["tested"],"tier":ReadinessTier.TIER_2.value}, PlanningDomain.LOGISTICS)
        for profile in CapabilityProfile:
            self.execute(ActionKind.ASSESS_PROFILE, {"profile":profile.value,"score":0.9,"evidence_refs":["urn:e"]}, PlanningDomain.SCIENCE_TECHNOLOGY)
        for baseline in ResilienceBaseline:
            self.execute(ActionKind.ASSESS_RESILIENCE_BASELINE, {"baseline":baseline.value,"score":0.9,"evidence_refs":["urn:e"]}, PlanningDomain.CIVIL_PREPAREDNESS)
        score = self.gym.scorecard_2030()
        self.assertEqual(score["profile_count"], 29)
        self.assertEqual(score["resilience_baseline_count"], 7)
        self.assertEqual(score["profile_coverage_standing"], Standing.ALIVE.value)
        self.assertTrue(score["rapid_adoption_within_24_months"])
        self.assertIn("not NATO certification", score["disclaimer"])

    def test_readiness_tier_is_abstract_evidence(self) -> None:
        receipt = self.execute(ActionKind.REVIEW_READINESS, {"review_id":"RR1","score":0.9,"findings":["tested"],"tier":ReadinessTier.TIER_1.value}, PlanningDomain.LOGISTICS)
        self.assertEqual(receipt.standing, Standing.ALIVE.value)
        self.assertEqual(self.gym.state["readiness_reviews"]["RR1"]["tier"], ReadinessTier.TIER_1.value)

    def test_replay_reproduces_exact_digest_and_parent_dag(self) -> None:
        self.execute(ActionKind.PROPOSE_REQUIREMENT, {"requirement_id":"R1","description":"redundancy","priority":"high"})
        self.execute(ActionKind.ALLOCATE_CAPACITY, {"requirement_id":"R1","participant":"ALLY-A","capacity_units":12})
        replay = PlanningGym.replay(self.gym.scenario_id, self.gym.receipts)
        self.assertEqual(replay.state_digest, self.gym.state_digest)
        self.assertEqual(self.gym.receipts[1].parent_receipt_ids, (self.gym.receipts[0].receipt_id,))

    def test_replay_detects_receipt_and_state_tampering(self) -> None:
        receipt = self.execute(ActionKind.PROPOSE_REQUIREMENT, {"requirement_id":"R1","description":"redundancy","priority":"high"})
        with self.assertRaisesRegex(ValueError, "BLOCKED:REPLAY_RECEIPT_ID_MISMATCH"):
            PlanningGym.replay(self.gym.scenario_id, [replace(receipt, reason="tampered")])
        with self.assertRaisesRegex(ValueError, "BLOCKED:REPLAY_RECEIPT_ID_MISMATCH"):
            PlanningGym.replay(self.gym.scenario_id, [replace(receipt, post_state_digest="0" * 64)])

    def test_ledger_round_trip(self) -> None:
        self.execute(ActionKind.REVIEW_READINESS, {"review_id":"R1","score":0.9,"findings":["ready"],"tier":ReadinessTier.TIER_3.value})
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "receipts.jsonl"
            self.gym.write_ledger(path)
            loaded = PlanningGym.read_ledger(path)
            self.assertEqual([x.as_dict() for x in loaded], [x.as_dict() for x in self.gym.receipts])
            self.assertEqual(PlanningGym.replay(self.gym.scenario_id, loaded).state_digest, self.gym.state_digest)

    def test_what_if_is_receipted_and_does_not_mutate_base(self) -> None:
        self.execute(ActionKind.PROPOSE_REQUIREMENT, {"requirement_id":"R1","description":"redundancy","priority":"high"})
        before = self.gym.state_digest
        result = self.gym.what_if(self.intent(ActionKind.ALLOCATE_CAPACITY, {"requirement_id":"R1","participant":"ALLY-B","capacity_units":5}), self.grant)
        self.assertEqual(result["standing"], Standing.ALIVE.value)
        self.assertEqual(self.gym.state_digest, before)
        self.assertNotEqual(result["branch_state_digest"], before)

    def test_bounded_design_space_preserves_every_lawful_combination(self) -> None:
        result = bounded_design_space({"planner":["a","b"],"verify":["strict","continuous"],"recovery":["checkpoint","replay"]}, [{"planner":"b","recovery":"checkpoint"}], max_combinations=8)
        self.assertEqual(result["theoretical"], 8)
        self.assertEqual(result["excluded"], 2)
        self.assertEqual(result["lawful"], 6)
        self.assertEqual(len(result["combinations"]), 6)

    def test_design_space_fails_closed_on_cost_or_unsafe_semantics(self) -> None:
        blocked = bounded_design_space({"a":range(5),"b":range(5)}, max_combinations=10)
        refused = bounded_design_space({"targeting package":["x"]})
        self.assertEqual(blocked["standing"], Standing.BLOCKED.value)
        self.assertEqual(refused["standing"], Standing.REFUSED.value)

    def test_planner_league_is_select_only_and_pareto_preserving(self) -> None:
        candidates = [
            PlannerEvaluation("p1", PlannerRole.ENTERPRISE_ARCHITECT, (PlanningDomain.DIGITAL_BACKBONE,), {"coverage":0.95,"resilience":0.82}),
            PlannerEvaluation("p2", PlannerRole.ENTERPRISE_ARCHITECT, (PlanningDomain.DIGITAL_BACKBONE,), {"coverage":0.84,"resilience":0.96}),
            PlannerEvaluation("p3", PlannerRole.LOGISTICS, (PlanningDomain.LOGISTICS,), {"coverage":0.99,"resilience":0.99}),
        ]
        result = planner_league(candidates, domain=PlanningDomain.DIGITAL_BACKBONE, role=PlannerRole.ENTERPRISE_ARCHITECT)
        self.assertEqual(result["admitted_count"], 2)
        self.assertEqual(result["pareto_frontier"], ["p1","p2"])
        self.assertFalse(result["actuation_authority"])


    def test_planner_portfolio_preserves_current_autofde_contract(self) -> None:
        portfolio = PlanningGym.manufacture_planner_portfolio(
            ["Astar=autofde_lab.hub.solver.astar:Astar", "MCTS=autofde_lab.hub.solver.mcts:MCTS"],
            roles=(PlannerRole.ENTERPRISE_ARCHITECT,),
            domains=(PlanningDomain.DIGITAL_BACKBONE, PlanningDomain.LOGISTICS),
            max_candidates=4,
        )
        self.assertEqual(portfolio.standing, Standing.ALIVE)
        self.assertEqual(len(portfolio.candidates), 4)
        self.assertTrue(all(candidate.authority_ref is None for candidate in portfolio.candidates))
        self.assertEqual(len(portfolio.digest), 64)

    def test_planner_portfolio_refuses_candidate_budget_overflow(self) -> None:
        portfolio = PlanningGym.manufacture_planner_portfolio(
            ["p1", "p2"],
            roles=(PlannerRole.CAPABILITY_PLANNER, PlannerRole.LOGISTICS),
            domains=(PlanningDomain.LOGISTICS, PlanningDomain.MEDICAL),
            max_candidates=7,
        )
        self.assertEqual(portfolio.standing, Standing.REFUSED)
        self.assertIn("REFUSED:CANDIDATE_BUDGET_EXCEEDED", portfolio.reason)
        self.assertEqual(portfolio.candidates, ())

    def test_ocel_projection_is_receipt_derived_and_non_actuating(self) -> None:
        receipt = self.execute(ActionKind.PROPOSE_REQUIREMENT, {"requirement_id":"R1","description":"redundancy","priority":"high"})
        payload = self.gym.to_ocel_payload()
        self.assertEqual(len(payload["events"]), 1)
        self.assertEqual(payload["events"][0]["id"], receipt.receipt_id)
        self.assertEqual(payload["objects"][0]["type"], "PlanRun")
        self.assertEqual(payload["events"][0]["relationships"][0]["qualifier"], "plan-run")

    def test_autofde_discovery_is_observation_only(self) -> None:
        result = PlanningGym.discover_autofde_planners()
        self.assertIn(result["standing"], {Standing.ALIVE.value, Standing.UNSUPPORTED.value})
        if result["standing"] == Standing.ALIVE.value:
            self.assertGreater(len(result["planners"]), 0)
        else:
            self.assertTrue(result["reason"].startswith("UNSUPPORTED:"))

    def test_optional_ecosystem_bridges_fail_typed_when_unavailable(self) -> None:
        intent = self.intent(ActionKind.PROPOSE_REQUIREMENT, {"requirement_id":"R1","description":"redundancy","priority":"high"})
        try:
            PlanningGym.to_gymact_intent(intent, self.gym.scenario_id)
        except RuntimeError as exc:
            self.assertEqual(str(exc), "UNSUPPORTED:GYMACT_NOT_INSTALLED")
        try:
            self.gym.to_wasm4pm_ocel_log()
        except RuntimeError as exc:
            self.assertEqual(str(exc), "UNSUPPORTED:WASM4PM_COMPAT_NOT_INSTALLED")

    def test_catalog_has_full_public_profile(self) -> None:
        catalog = self.gym.catalog()
        self.assertEqual(catalog["standing"], Standing.ALIVE.value)
        self.assertEqual(len(catalog["profiles_2030"]), 29)
        self.assertEqual(len(catalog["resilience_baselines"]), 7)
        self.assertGreaterEqual(len(catalog["public_sources"]), 12)
        self.assertNotIn("armaments", catalog["domains"])

    def test_pack_ontology_parses_and_safety_gate_returns_zero_rows(self) -> None:
        try:
            import rdflib
        except ImportError as exc:  # pragma: no cover - verifier extra owns this dependency
            self.skipTest(str(exc))
        graph = rdflib.Graph()
        graph.parse(ROOT / "ggen/ww3gym-planning-pack/ontology.ttl", format="turtle")
        self.assertGreaterEqual(len(graph), 300)
        gate = (ROOT / "ggen/ww3gym-planning-pack/gates/010_safe_scope.rq").read_text()
        self.assertEqual(list(graph.query(gate)), [])

    def test_cli_demo_and_profile_are_alive(self) -> None:
        env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
        demo = subprocess.run([sys.executable, "-m", "ww3gym.runtime", "demo"], cwd=ROOT, env=env, capture_output=True, text=True, check=False)
        profile = subprocess.run([sys.executable, "-m", "ww3gym.runtime", "profile-2030", "--compact"], cwd=ROOT, env=env, capture_output=True, text=True, check=False)
        self.assertEqual(demo.returncode, 0, demo.stderr)
        self.assertEqual(profile.returncode, 0, profile.stderr)
        demo_json = json.loads(demo.stdout); profile_json = json.loads(profile.stdout)
        self.assertEqual(demo_json["standing"], Standing.ALIVE.value)
        self.assertTrue(demo_json["replay_identical"])
        self.assertEqual(profile_json["profile_count"], 29)


if __name__ == "__main__":
    unittest.main()

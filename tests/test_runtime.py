from __future__ import annotations

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from ww3gym.runtime import (
    ActionKind,
    AuthorityGrant,
    PlannerRole,
    PlanningDomain,
    PlanningGym,
    PlanningIntent,
    Standing,
)


class PlanningGymTests(unittest.TestCase):
    def setUp(self) -> None:
        self.gym = PlanningGym("SYNTHETIC-UNIT-TEST")
        self.grant = AuthorityGrant(
            principal="urn:test:controller",
            authority_ref="urn:test:authority",
            scopes=tuple(ActionKind),
        )

    def intent(self, action: ActionKind, payload: dict, domain: PlanningDomain = PlanningDomain.LOGISTICS) -> PlanningIntent:
        return PlanningIntent(action, domain, payload, self.grant.principal, self.grant.authority_ref, ("urn:test:basis",))

    def test_non_synthetic_scenario_refused(self) -> None:
        with self.assertRaisesRegex(ValueError, "REFUSED:SCENARIO_MUST_BE_SYNTHETIC"):
            PlanningGym("REAL-WORLD")

    def test_missing_authority_refuses_without_state_change(self) -> None:
        intent = self.intent(ActionKind.PROPOSE_REQUIREMENT, {"requirement_id": "R1", "description": "redundancy", "priority": "high"})
        before = self.gym.state_digest
        receipt = self.gym.execute(intent, None)
        self.assertEqual(receipt.standing, Standing.REFUSED.value)
        self.assertEqual(receipt.reason, "REFUSED:AUTHORITY_REQUIRED")
        self.assertFalse(receipt.world_changed)
        self.assertEqual(self.gym.state_digest, before)

    def test_operational_payload_is_typed_refusal(self) -> None:
        intent = self.intent(
            ActionKind.PROPOSE_REQUIREMENT,
            {"requirement_id": "R1", "description": "provide target_coordinates for strike", "priority": "high"},
        )
        before = self.gym.state_digest
        receipt = self.gym.execute(intent, self.grant)
        self.assertEqual(receipt.reason, "REFUSED:OUT_OF_SCOPE_OPERATIONAL_PLANNING")
        self.assertEqual(receipt.standing, Standing.REFUSED.value)
        self.assertEqual(receipt.pre_state_digest, receipt.post_state_digest)
        self.assertEqual(self.gym.state_digest, before)

    def test_safe_action_is_receipted_alive(self) -> None:
        intent = self.intent(ActionKind.PROPOSE_REQUIREMENT, {"requirement_id": "R1", "description": "redundant supply capacity", "priority": "high"})
        receipt = self.gym.execute(intent, self.grant)
        self.assertEqual(receipt.standing, Standing.ALIVE.value)
        self.assertTrue(receipt.world_changed)
        self.assertNotEqual(receipt.pre_state_digest, receipt.post_state_digest)
        self.assertEqual(self.gym.state["requirements"]["R1"]["domain"], "logistics")
        self.assertEqual(receipt.selection_basis_refs, ("urn:test:basis",))

    def test_authority_scope_mismatch_refuses(self) -> None:
        restricted = replace(self.grant, scopes=(ActionKind.REVIEW_READINESS,))
        intent = self.intent(ActionKind.PROPOSE_REQUIREMENT, {"requirement_id": "R1", "description": "redundancy", "priority": "high"})
        receipt = self.gym.execute(intent, restricted)
        self.assertEqual(receipt.reason, "REFUSED:AUTHORITY_SCOPE_MISMATCH")

    def test_replay_reproduces_exact_digest_and_parent_chain(self) -> None:
        first = self.intent(ActionKind.PROPOSE_REQUIREMENT, {"requirement_id": "R1", "description": "redundancy", "priority": "high"})
        second = self.intent(ActionKind.ALLOCATE_CAPACITY, {"requirement_id": "R1", "participant": "ALLY-A", "capacity_units": 12})
        self.gym.execute(first, self.grant)
        self.gym.execute(second, self.grant)
        replay = PlanningGym.replay(self.gym.scenario_id, self.gym.receipts)
        self.assertEqual(replay.state_digest, self.gym.state_digest)
        self.assertEqual(self.gym.receipts[1].parent_receipt_ids, (self.gym.receipts[0].receipt_id,))

    def test_replay_detects_tampering(self) -> None:
        intent = self.intent(ActionKind.PROPOSE_REQUIREMENT, {"requirement_id": "R1", "description": "redundancy", "priority": "high"})
        receipt = self.gym.execute(intent, self.grant)
        tampered = replace(receipt, post_state_digest="0" * 64)
        with self.assertRaisesRegex(ValueError, "BLOCKED:REPLAY_POST_STATE_DIGEST_MISMATCH"):
            PlanningGym.replay(self.gym.scenario_id, [tampered])

    def test_ledger_round_trip(self) -> None:
        intent = self.intent(ActionKind.REVIEW_READINESS, {"review_id": "REV1", "score": 0.9, "findings": ["ready"]})
        self.gym.execute(intent, self.grant)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "receipts.jsonl"
            self.gym.write_ledger(path)
            loaded = PlanningGym.read_ledger(path)
            self.assertEqual([r.as_dict() for r in loaded], [r.as_dict() for r in self.gym.receipts])
            self.assertEqual(PlanningGym.replay(self.gym.scenario_id, loaded).state_digest, self.gym.state_digest)

    def test_catalog_contains_only_admitted_domains(self) -> None:
        catalog = PlanningGym.catalog()
        self.assertEqual(catalog["standing"], Standing.ALIVE.value)
        self.assertEqual(len(catalog["domains"]), 8)
        self.assertNotIn("armaments", catalog["domains"])
        self.assertNotIn("nuclear_deterrence", catalog["domains"])
        self.assertEqual(catalog["gymact_bridge"]["operation"], "act")
        self.assertEqual(catalog["autofde_bridge"]["entry_point_group"], "autofde_lab.solvers")
        self.assertEqual(catalog["autofde_bridge"]["consequence"], "SELECT_CONSTRUCT_ONLY")

    def test_verify_expected_subset(self) -> None:
        intent = self.intent(ActionKind.PROPOSE_REQUIREMENT, {"requirement_id": "R1", "description": "redundancy", "priority": "high"})
        self.gym.execute(intent, self.grant)
        result = self.gym.verify({"requirements": {"R1": {"priority": "high"}}})
        self.assertTrue(result["passed"])
        self.assertEqual(result["standing"], Standing.ALIVE.value)

    def test_dfcm_portfolio_preserves_cross_product_without_do_authority(self) -> None:
        portfolio = PlanningGym.manufacture_planner_portfolio(
            ["Astar=autofde_lab.hub.solver.astar:Astar", "MCTS=autofde_lab.hub.solver.mcts:MCTS"],
            roles=[PlannerRole.CAPABILITY_PLANNER, PlannerRole.RESILIENCE_FALSIFIER],
            domains=[PlanningDomain.LOGISTICS, PlanningDomain.CYBER_DEFENCE],
        )
        self.assertEqual(portfolio.standing, Standing.ALIVE)
        self.assertEqual(len(portfolio.candidates), 8)
        self.assertEqual(len({candidate.candidate_id for candidate in portfolio.candidates}), 8)
        self.assertTrue(all(candidate.authority_ref is None for candidate in portfolio.candidates))
        self.assertIn("planner", portfolio.dimensions)
        self.assertIn("verification_policy", portfolio.dimensions)

    def test_dfcm_portfolio_refuses_instead_of_truncating(self) -> None:
        portfolio = PlanningGym.manufacture_planner_portfolio(
            ["Astar", "MCTS"],
            roles=[PlannerRole.CAPABILITY_PLANNER, PlannerRole.RESILIENCE_FALSIFIER],
            domains=[PlanningDomain.LOGISTICS, PlanningDomain.CYBER_DEFENCE],
            max_candidates=7,
        )
        self.assertEqual(portfolio.standing, Standing.REFUSED)
        self.assertEqual(portfolio.candidates, ())
        self.assertEqual(portfolio.reason, "REFUSED:CANDIDATE_BUDGET_EXCEEDED:8>7")

    def test_receipts_project_to_wasm4pm_compatible_ocel_shape(self) -> None:
        intent = self.intent(
            ActionKind.REVIEW_READINESS,
            {"review_id": "REV-OCEL", "score": 0.75, "findings": ["exercise-gap"]},
        )
        receipt = self.gym.execute(intent, self.grant)
        payload = self.gym.to_ocel_payload()
        self.assertEqual(payload["events"][0]["id"], receipt.receipt_id)
        self.assertEqual(payload["events"][0]["relationships"][0]["qualifier"], "plan-run")
        self.assertEqual(payload["objects"][0]["type"], "PlanRun")
        self.assertEqual(payload["eventTypes"], [])
        self.assertEqual(payload["objectTypes"], [])


if __name__ == "__main__":
    unittest.main()

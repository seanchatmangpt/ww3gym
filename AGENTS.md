# Agent instructions — ww3gym

## Mission

Manufacture a governed strategic/tabletop capability-planning gym from admitted public semantics. The project exists to train and evaluate planning, interoperability, logistics, resilience, consensus, and readiness reasoning in synthetic exercises.

## Foundational order

Preserve → Fence/Chesterton → Calculus → Exclusions → Falsifier → Extension → Operationalization.

Runtime flow is:

`parse → route → admit/refuse → construct → BRCE execute → receipt → replay → standing`

SELECT and CONSTRUCT never grant DO authority. Every state-changing action requires an explicit exercise authority grant and emits a receipt. No hook or planner output may actuate directly.

## Safety fence

The executable ontology is intentionally narrower than NATO's public planning domain. This repository MUST NOT implement or optimize real-world targeting, target coordinates, weapons employment, munitions selection, strike sequencing, attack routes, fire missions, kill chains, weaponeering, or battle-damage assessment. Real-world current-conflict locations and force movements are outside the admitted subject.

Synthetic capability/readiness exercises are admitted. Requests that cross the fence are `REFUSED:OUT_OF_SCOPE_OPERATIONAL_PLANNING` and MUST leave state unchanged.

## Source hierarchy

1. `ggen/ww3gym-planning-pack/ontology.ttl` is the canonical planning ABox/classification graph.
2. Public ontologies own semantics; ww3gym-specific terms classify exercise facts rather than replacing PROV-O, SKOS, P-PLAN, SOSA/SSN, ORG, ODRL, and DCTERMS.
3. `ggen/.../gates/` falsifies unsafe or incomplete projection facts.
4. `ggen/.../templates/` deterministically projects runtime catalogs from admitted facts.
5. `src/ww3gym/runtime.py` is the bounded local reference runtime and BRCE-like DO boundary.
6. Receipts are evidence of observed local execution only; they are not NATO certification or authorization.

## Verification

Run locally before publication:

```bash
python -m unittest discover -s tests -v
python -m compileall -q src
PYTHONPATH=src python -m ww3gym.runtime demo
PYTHONPATH=src python -m ww3gym.runtime catalog
```

When `ggen` is installed, additionally run graph validation, dry-run sync, real sync into a fresh consumer, and receipt verification. Absence of a ggen runtime is `UNSUPPORTED`, never silently promoted to ALIVE.

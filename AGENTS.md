# Agent instructions — ww3gym

## Mission

Manufacture a governed strategic/tabletop capability-planning gym from admitted public semantics. The project trains and evaluates capability development, coalition interoperability, logistics, civil resilience, digital transformation, assurance, readiness reasoning, exercises, portfolio decisions, and recovery in synthetic worlds.

It is not an operational warfighting, targeting, weapons-employment, or real-world force-movement system.

## Foundational order

Preserve → Fence/Chesterton → Calculus → Exclusions → Falsifier → Extension → Operationalization.

Runtime flow:

`parse → route → admit/refuse → construct → BRCE execute → receipt → replay → standing`

SELECT and CONSTRUCT never grant DO authority. Planner-league and combinatorial-maximalism functions are SELECT-only. Every state-changing exercise action requires an explicit authority grant and emits a deterministic receipt. Hooks and planner outputs manufacture intents; they never actuate directly.

## Canonical source hierarchy

1. `ggen/ww3gym-planning-pack/ontology.ttl` is the canonical public-source classification graph.
2. Public ontologies own general semantics; ww3gym terms classify bounded exercise facts rather than replacing PROV-O, SKOS, SOSA/SSN, ODRL, DCTERMS and SHACL.
3. `ggen/ww3gym-planning-pack/gates/010_safe_scope.rq` is a fail-closed manufacture gate.
4. `ggen/ww3gym-planning-pack/templates/planning_catalog.py.tmpl` is the deterministic projection surface.
5. `src/ww3gym/models.py` owns stable value objects, public profile identifiers, safety vocabulary and deterministic identity.
6. `src/ww3gym/core.py` is the exclusive local DO/receipt/replay kernel.
7. `src/ww3gym/ecosystem.py` owns AutoFDE planner discovery/portfolio manufacture, CMCA exploration and OCEL/wasm4pm evidence projection; these surfaces never gain DO authority.
8. `src/ww3gym/runtime.py` is the stable façade/CLI and does not create a parallel actuation path.
9. Receipts prove observed local execution only. They do not establish NATO certification, endorsement, operational authority, or classified standing.

## 2030 admitted capability envelope

The public profile includes:

- five NDPP-inspired capability-planning phases;
- digital backbone, data sharing, digital interoperability and coherence;
- data-centric governance, federated ICAM, Zero Trust and post-quantum migration assessment;
- PACE service continuity and mission-critical service resilience;
- cloud/edge, digital engineering, software-defined defence classification, secure supply chain and open architectures;
- responsible AI, human-machine collaboration and TEVV evidence;
- rapid-adoption timing and innovation portfolio evidence;
- all seven public civil-resilience baseline requirements;
- logistics, medical, energy, transport, industrial-scale, cyber-defence, space-service and modeling/simulation resilience profiles;
- abstract readiness tiers from the public NATO Force Model;
- dependency graphs with SCC/cycle/critical-node analysis;
- bounded combinatorial design-space manufacture and planner-league Pareto selection;
- synthetic stressors, observations, lessons, investments, consensus and scorecards;
- deterministic receipt identity, parent-chain verification, replay and receipted what-if branches.

This profile is deliberately extensible: new public requirements are graph facts plus tests, not hand-coded authority.

## Safety fence

The runtime MUST refuse real-world operational attack planning and leave state unchanged. Forbidden semantics include target coordinates, targeting packages, weapons or munitions employment/selection, strike sequencing, attack routes, fire missions, kill chains, weaponeering, battle-damage assessment, exact unit positions, force movements and deployment-route planning.

Do not weaken the fence to make a scenario pass. Do not treat publicly available operational details as admitted merely because they are public.

## Verification

Run locally before publication:

```bash
python -m pip install -e '.[verify]'
python -m unittest discover -s tests -v
python -m compileall -q src
ww3gym demo
ww3gym catalog
ww3gym profile-2030 --compact
```

When an actual compatible `ggen` runtime is present, additionally run graph validation, dry-run sync, real sync into a fresh consumer, generated-tree drift checking and ggen receipt verification. Absence of that runtime is `UNSUPPORTED`; it is never promoted from static graph/SPARQL validation to ggen-runtime `ALIVE`.

# ww3gym

`ww3gym` is a governed **synthetic 2030 capability-planning gym** built on the Chatman ecosystem boundary:

> **ggen manufactures → planners SELECT/CONSTRUCT → GymAct/BRCE owns DO → receipts bind consequences → replay proves the local causal chain.**

The implemented profile is grounded in public NATO material current through August 2026. It is **not NATO software, doctrine, endorsement, certification, classified planning material, or an operational targeting/weapons system**.

## What is implemented

The v26.8.12 branch implements the public 2030 capability envelope as executable exercise semantics rather than a document-only roadmap.

| Capability family | Executable surface |
| --- | --- |
| Defence capability planning | Five NDPP-inspired phases, requirements, capability targets, abstract capacity, investments, consensus and review |
| Digital transformation | Digital Backbone, cloud/edge, Digital Coherence, Digital Engineering and Software Defined Defence profile assessment |
| Data | Governed data products with owner, classification label, metadata, access policy, schema and quality evidence |
| Interoperability | Technical, procedural, human and information dimensions plus open-architecture/standards profile |
| Cyber and mission assurance | Zero Trust, federated ICAM, post-quantum migration, secure supply chain, mission-critical service resilience and PACE |
| AI | Responsible AI, human-machine collaboration and TEVV evidence profiles |
| Resilience | All seven public civil-preparedness baseline requirements, synthetic stressors, observations, recovery evidence and lessons |
| Logistics and readiness | Logistics/energy/transport/medical profiles and abstract public NATO Force Model readiness bands |
| Innovation | Rapid-adoption clock, TEVV evidence, industrial-scale and supply-chain risk surfaces |
| Modeling and simulation | Synthetic scenario-only gym with receipted what-if branches and deterministic replay |
| Enterprise architecture | Dependency graph, strongly connected components, cycles and critical-node concentration analysis |
| Planner ecosystem | AutoFDE `autofde_lab.solvers` entry-point discovery without importing/executing planners; bounded planner×role×domain manufacture; observed-metric ranking and Pareto frontier; no ambient actuation |
| Combinatorial maximalism | Bounded exhaustive lawful design-space enumeration with explicit incompatibility edges and fail-closed cost bounds |
| Evidence | Deterministic SHA-256 receipt identity, authority binding, selection evidence, parent DAG, pre/post digests, tamper detection, replay and wasm4pm-compatible OCEL projection |

The 2030 scorecard tracks **29 public capability profiles** and distinguishes scorecard execution from profile-evidence coverage. `ALIVE` profile coverage means the synthetic evidence model is complete for the declared public profile; it does not mean a nation, force, system, or organization is operationally ready or NATO-certified.

## Public 2030 profile

The graph currently classifies these public themes:

- NATO Digital Backbone and federated cloud/edge;
- Alliance Data Sharing Ecosystem and data-centric governance;
- digital interoperability and digital coherence;
- federated identity/credential/access management, Zero Trust and post-quantum cryptography;
- mission-critical service continuity using PACE;
- secure software/hardware supply chains, open architectures and standards;
- Digital Engineering and Software Defined Defence;
- responsible AI, human-machine collaboration and AI TEVV;
- rapid adoption, including the public 24-month adoption objective;
- digital workforce and continuous learning;
- civil, medical, energy, transport and logistics resilience;
- industrial scale and manufacturing-capacity planning at an abstract capability level;
- modeling/simulation, space-service resilience and cyber defence.

The ontology is the extension point. Additional **public, non-operational** requirements should be added as facts and projection tests instead of widening runtime authority ad hoc.

## Ecosystem composition

The implementation preserves the existing authority-separated ecosystem seams:

```text
public NATO semantics + ww3gym ontology
                 │
                ggen
                 │
         ww3gym synthetic world
                 │
      AutoFDE planner registry
       SELECT / CONSTRUCT only
                 │
          PlanningIntent
                 │
        core.py DO boundary
                 │
        GymAct / BRCE seam
                 │
              Receipt
              /     \
          replay    OCEL
                     │
            wasm4pm evidence
```

`discover_autofde_planners()` inspects the `autofde_lab.solvers` entry-point registry without importing or executing solvers. `manufacture_planner_portfolio()` constructs the bounded reversible planner × role × domain graph and refuses candidate-budget overflow instead of truncating it. `to_ocel_payload()` projects the receipt ledger into the existing `PlanRun` process-evidence shape; `to_wasm4pm_ocel_log()` late-binds only when the compatibility package is actually installed. None of these adapters carries an authority reference or can bypass `core.py`.

## Hard exclusions

`ww3gym` refuses real-world operational attack planning. Target coordinates, targeting packages, weapons/munitions employment or selection, strike sequencing, attack routes, fire missions, kill chains, weaponeering, battle-damage assessment, exact unit positions, force movements and deployment-route planning are outside the admitted ontology.

A refused action emits a typed receipt, has identical pre/post state digests and cannot mutate the world.

## Quick start

```bash
python -m pip install -e '.[verify]'
ww3gym catalog
ww3gym profile-2030
ww3gym demo
ww3gym planner-league
```

`ww3gym demo` executes a complete synthetic evidence profile: capability target, governed data product, PACE plan, TEVV record, rapid-adoption path, consensus, readiness evidence, all seven resilience baselines, all 29 public capability profiles, dependency analysis, a bounded combinatorial design space and a planner-league selection. It then replays the receipt chain and requires an identical final digest.

To score a previously written ledger:

```bash
ww3gym scorecard --scenario SYNTHETIC-MY-EXERCISE --ledger receipts.jsonl
ww3gym verify-ledger --scenario SYNTHETIC-MY-EXERCISE --ledger receipts.jsonl
```

## ggen pack

`ggen/ww3gym-planning-pack` follows the existing GymAct ggen-manufacture direction:

```text
public NATO sources
        ↓
ontology.ttl  ← canonical bounded classification
        ↓
010_safe_scope.rq  ← fail-closed falsifier
        ↓
planning_catalog.py.tmpl
        ↓
generated catalog projection
        ↓
planner SELECT / CONSTRUCT
        ↓
GymAct / BRCE-compatible authority boundary
        ↓
receipt → replay → standing
```

The generated tree is a projection. The ontology and gate are the editing surfaces. `ww3gym` does not duplicate GymAct authority and does not give AutoFDE planners direct DO access.

## Verification

The repository verifier runs:

```bash
python -m unittest discover -s tests -v
python -m compileall -q src
ww3gym demo
ww3gym catalog
ww3gym profile-2030 --compact
```

The test suite parses the Turtle graph with RDFLib and executes the SPARQL manufacture gate, so ontology syntax and the declared safety projection are exercised in CI. Actual `ggen sync` execution requires a compatible `ggen` binary and remains a separate standing claim.

## Public references

The classification graph records provenance to public NATO sources, including:

- Alliance Digital Strategy (13 January 2026)
- Digital Transformation Implementation Strategy 2.0 (26 May 2026)
- Data Strategy for the Alliance (5 May 2025)
- NATO Digital Backbone (13 December 2024)
- Rapid Adoption Action Plan (25 June 2025)
- Strategy for Industry-NATO Cooperation (8 July 2026)
- NATO Innovation Scale-Up Package (8 July 2026)
- Resilience, civil preparedness and Article 3
- Interoperability: connecting forces
- NATO logistics readiness public update (28 April 2026)
- NATO Force Model
- NATO public responsible-AI material
- NATO Defence Planning Process

Exact source URLs are machine-readable in `ontology.ttl` and in `ww3gym catalog`.

# ww3gym

`ww3gym` is a governed strategic/tabletop capability-planning gym built on the Chatman ecosystem boundary: **ggen manufactures; planners SELECT/CONSTRUCT; GymAct/BRCE owns DO; receipts bind consequences; replay proves the local causal chain**.

The initial profile is inspired by NATO's public NATO Defence Planning Process (NDPP) and public material on interoperability and computer-assisted exercises. It is **not NATO software, doctrine, endorsement, certification, or an operational planning system**.

## Admitted subject

The runtime exercises five capability-planning phases: political guidance, determine requirements, apportion capability targets, facilitate implementation, and review results. It deliberately admits only eight non-kinetic capability domains: civil preparedness, consultation/C2 interoperability, cyber defence/resilience, logistics, medical, resources, science and technology, and standardization/interoperability.

The world is synthetic. Actions manipulate abstract requirements, capacity units, consensus records, resilience stressors, and readiness reviews. Every DO requires a scoped exercise authority grant and returns a deterministic receipt with pre/post state digests and selection evidence. A receipt ledger can be replayed from the initial state; any digest mismatch fails closed.

## Hard exclusions

The runtime refuses operational attack planning. Target coordinates, weapons or munitions employment, strike sequencing, attack routes, fire missions, kill chains, weaponeering, battle-damage assessment, and equivalent payloads are outside the admitted ontology and produce `REFUSED:OUT_OF_SCOPE_OPERATIONAL_PLANNING` without changing state.

## Quick start

```bash
python -m pip install -e .
ww3gym catalog
ww3gym demo
```

Or without installation:

```bash
PYTHONPATH=src python -m ww3gym.runtime demo
```

`demo` executes a synthetic logistics-capacity planning episode, records consensus and a readiness review, verifies the resulting state, replays its receipt DAG, and reports whether the final digest is identical.

## ggen pack

`ggen/ww3gym-planning-pack` follows the GymAct ggen-pack pattern. `ontology.ttl` is source, the SPARQL gate rejects unsafe capability bindings or incomplete catalog entries, and `planning_catalog.py.tmpl` projects the admitted action/domain catalog. `ggen.toml` is the consumer contract.

The pack is designed to compose with GymAct's existing `gymact-bridge-pack`; it does not duplicate GymAct authority or receipt machinery.

## Public references

The classification profile was derived from public descriptions, not copied doctrine text:

- NATO Defence Planning Process: https://www.nato.int/en/what-we-do/introduction-to-nato/nato-defence-planning-process
- NATO ACT, human interoperability and model events: https://www.act.nato.int/article/interoperability-starts-with-people/
- NCI Agency, simulation and computer-assisted exercises: https://www.ncia.nato.int/about-us/newsroom/simulation-and-computerassisted-exercises

For production use, pin and review the relevant public source versions and any organization-specific governance separately.

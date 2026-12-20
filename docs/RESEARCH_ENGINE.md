# R/Q Research and Composition Engine

## Objective

Discover valid R/Q pairs for a requested order, including larger orders, while preserving the original AWFAQI construction method. The engine searches for structured solutions; it must not silently substitute random or unrelated matrices.

## Search stages

1. **Target specification** — requested order n, source constraints, allowed construction methods, and resource limits.
2. **R candidate generation** — enumerate or compose candidate R matrices using documented transformations and approved smaller sources where applicable.
3. **R screening** — check shape, integer domain, row/column permutations, and both diagonal permutation constraints.
4. **Q candidate search** — search for a Q matrix compatible with the selected R. Check range, line sums, and that the positions belonging to each R rank contain 1..n exactly once.
5. **Pair screening** — ensure all ordered (R,Q) pairs are unique.
6. **A construction** — compute A = n × (R − 1) + Q.
7. **Full audit** — run the same complete audit required for imported candidates.
8. **Candidate recording** — store passing and failing outcomes with provenance; never auto-approve.

## Search modes

- **Exact search:** exhaustive search for small orders where the state space is tractable.
- **Constraint search:** use a constraint solver with explicit constraints and reproducible configuration.
- **Composition search:** construct a larger candidate from identified smaller source matrices and a documented composition rule. Composition is a hypothesis until the complete resulting R/Q/A audit passes.
- **Research mode:** investigate general R/Q generation laws separately from finding isolated valid examples.

## Composition hypotheses to investigate

The research backlog includes possible constructions for orders 800, 900, and 1000 using smaller approved orders. These are candidate strategies, not mathematical guarantees:
- 800: investigate a composition involving 8 and 10 (including the previously discussed 8×8 and 10×10 sources).
- 900: investigate a composition involving 9 and 100.
- 1000: investigate a composition involving 100.

The implementation must define the exact mapping of cells and values before claiming a composition is valid. A product of orders alone is not a proof that the resulting R/Q/A matrices satisfy AWFAQI.

## Reproducibility and limits

Every search run records target order, algorithm/version, source candidate IDs, parameters, resource/time limits, solver status, and a reproducibility seed where relevant. A timeout or incomplete search is reported as inconclusive, never as a proof that no solution exists.

## Required outputs

- Candidate R, Q, and derived A (or a reference to their immutable stored files).
- Search run metadata and provenance.
- Screening results and full audit report.
- Outcome: found, no solution within completed search space, timeout, cancelled, or error.
- Explicit approval state, initially `pending` for every new candidate.

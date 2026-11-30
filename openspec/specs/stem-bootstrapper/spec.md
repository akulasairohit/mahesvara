# Specification: Self-Bootstrapping Stem ROM (`stem-bootstrapper`)

## Purpose
Build a 100% self-contained, zero-external-dictionary Sanskrit Stem ROM that bootstraps from the workspace's own ground truth (`ganapatha/*.txt` + `dhatupatha/*.txt`) and monotonically grows by forward-certifying stems extracted from verified Sanskrit texts (such as `corpora/bhagavad_gita.json`).

## Requirements

### Requirement: Ground-Truth Seed Initialization (Zero External Systems)
The bootstrapper MUST initialize its seed lexicon exclusively from:
- All 26 files in `ganapatha/*.txt` (filtered through Layer 0 `MahesvaraISA`)
- All 2,257 verbal roots in `dhatupatha/01.txt–10.txt`

### Requirement: Forward-Certification Admission Gate
A candidate stem extracted from an ingested text (via morphological stripping or `DeterministicReverseSandhi`) MUST ONLY be admitted to the Stem ROM if running our deterministic forward `FullSubantaEngine` or forward Boolean Sandhi cores reproduces the exact observed surface token.

### Requirement: Monotonicity & Fixed-Point Convergence
- Every bootstrapping pass MUST be monotone (`L_t ⊆ L_{t+1}`).
- Iteration MUST halt cleanly when a pass discovers `0` new stems (`L_{t+1} == L_t`).

### Requirement: Lean 4 Kernel-Verified Guarantees
`lean/PaniniProofs/StemBootstrap.lean` MUST prove (with zero `sorry` and zero custom axioms):
1. Monotonicity of every bootstrap step (`s ∈ L -> s ∈ step L`).
2. Inductive soundness across arbitrary `k` passes (100% of ROM entries remain forward-certified).
3. Fixed-point invariance (`step L = L -> iterate step k L = L`).

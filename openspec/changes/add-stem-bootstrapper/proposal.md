# Change: Add Self-Bootstrapping Stem ROM & Lean 4 Soundness Proofs

## Why
Eliminate any dependency on external dictionaries or third-party Sanskrit parsers by bootstrapping our own verified Layer 0 6-bit Stem ROM directly from `ganapatha/`, `dhatupatha/`, and verified Sanskrit texts.

## What Changes
- **Added `openspec/specs/stem-bootstrapper/spec.md`**
- **Added `src/stem_bootstrapper.py`:** Full 26-file `ganapatha/` loader + forward-certified morphological stem extractor + iterative reverse-sandhi fixed-point loop + Layer 0 6-bit ROM packer.
- **Added `lean/PaniniProofs/StemBootstrap.lean`:** Kernel-checked proofs of monotonicity, inductive soundness, and fixed-point stability.

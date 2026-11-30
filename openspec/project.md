# Project: Panini Boolean Hardware Core (Section9)

## Purpose
Build a 100% glass-box, deterministic, pure-Boolean hardware architecture for Pāṇinian Sanskrit phonology and morphology, directly grounded in the four canonical text sources in this workspace:
- `mahesvara_sutrani.txt` (14 Māheśvara Sūtras — the Phoneme ISA)
- `ashtadhyayi/` (32 pāda files — the rule & conflict-resolution logic)
- `dhatupatha/` (10 gaṇa files — the verbal root ROM)
- `ganapatha/` (26 gaṇa files — the set-membership ROM)
- `unadi/` (5 pāda files — extension suffixes)

## Architectural Principles
1. **Zero Floating-Point / Zero Probabilistic Weights:** Every predicate, conflict-resolution gate, and rewrite multiplexer is pure Boolean combinational/sequential logic (`AND`, `OR`, `NOT`, `XOR`, `MUX`, registers), directly synthesizable to transistors / FPGA LUTs.
2. **Māheśvara Sūtra ISA:** The 42 base phonemes in `mahesvara_sutrani.txt` define a 6-bit linear index (`0..41`). Every *Pratyāhāra* (`1.1.71`) compiles to a hardware range comparator `(base >= L) AND (base <= R)`.
3. **Explicit Conflict Resolution:** *Apavāda* (exception) rules suppress *Utsarga* (general) rules via explicit inhibitory gates (`AND (NOT exception)`). Optional rules (*vibhāṣā* / *vā*) are controlled by explicit 1-bit external pins so the circuit is strictly deterministic for any fixed pin configuration.
4. **Formal Verification First:** Every hardware module is backed by an exhaustive Boolean proof (verifying determinism, mutual exclusion of winning rules, termination, and ground-truth accuracy) and emits synthesizable Verilog alongside a Z3 SMT verification script.

## Directory Layout
- `openspec/` — OpenSpec specifications and active change proposals
- `src/` — Python ISA compiler, Boolean gate-level circuit engine, and Sandhi core
- `hw/` — Synthesizable Verilog RTL and simulation testbenches
- `verify/` — Exhaustive Boolean verifier, Sanskrit test suite, and Z3 SMT script

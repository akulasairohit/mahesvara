# Change: Add Boolean Svara-Sandhi Hardware Prototype

## Why
Establish the first formally verified, pure-Boolean hardware core derived directly from `mahesvara_sutrani.txt` and `ashtadhyayi/6.1.txt`, proving determinism, mutual exclusion, and gate-level synthesizability before scaling to Hal-Sandhi, *Tripādī*, and *Dhātupāṭha* ROMs.

## What Changes
- **Added `src/mahesvara_isa.py`:** Parses `mahesvara_sutrani.txt` into the 10-bit phoneme ISA, Devanagari/phoneme codec, and automatic *Pratyāhāra* range compiler.
- **Added `src/boolean_gates.py`:** Pure Boolean gate-level evaluator (`AND`, `OR`, `NOT`, `XOR`, `MUX`, N-bit comparators) with exact gate counting.
- **Added `src/sandhi_core.py`:** Gate-level implementation of the 6 core Svara-Sandhi sūtras (`6.1.101`, `6.1.88`, `6.1.87`, `6.1.77`, `6.1.109`, `6.1.78`) + Verilog code generator.
- **Added `hw/panini_sandhi_core.v` & `hw/tb_panini_sandhi_core.v`:** Synthesizable RTL and testbench.
- **Added `verify/verify_exhaustive.py` & `verify/verify_z3.py`:** Exhaustive finite-domain formal proof and Z3 SMT proof script.

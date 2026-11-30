# Change: Add Piṅgala Prosody Co-Processor & Combinatorial Compression Core

## Why
Integrate `pingala/1.txt` and `pingala/8.txt` directly onto the Layer 0 10-bit *Māheśvara* Phoneme Bus to provide:
1. A hardware-synthesizable Boolean *Guru/Laghu* scanner and 3-bit *gaṇa* slicer (Stage 3 co-processor).
2. Mathematically proved bijective *Naṣṭa/Uddiṣṭa* and *Meru Prastāra* enumerative coding.
3. Real, lossless Sanskrit verse compression (benchmarked against UTF-8 and `zlib`).

## What Changes
- **Added `openspec/specs/pingala-prosody-codec/spec.md`**
- **Added `src/pingala_core.py`:** Boolean syllable weight scanner, 3-bit *gaṇa* slicer, *Naṣṭa/Uddiṣṭa*, *Saṅkhyā*, *Meru Prastāra* enumerative rank/unrank, Layer 0 lossless verse bit-packer, and Verilog generator.
- **Added `hw/pingala_prosody_core.v` & `hw/tb_pingala_prosody_core.v`**
- **Added `verify/verify_pingala.py`:** Exhaustive bijectivity proofs (`n = 1..12`), classical verse prosody verification, and lossless compression benchmarks.

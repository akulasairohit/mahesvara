# Māheśvara-10 / Māheśvara-6: Formally Verified Binary Phoneme Representation & Combinational Boolean Sandhi Core

[![Live Web Interface](https://img.shields.io/badge/Live_Demo-akulasairohit.github.io%2Fmahesvara-1d4ed8)](https://akulasairohit.github.io/mahesvara/)
[![Lean 4 Verified](https://img.shields.io/badge/Lean_4_Kernel-57_Theorems_(0_sorry)-16a34a)](./lean/PaniniProofs.lean)
[![Verilog RTL](https://img.shields.io/badge/Verilog_RTL-3%2C737_Logic_Gates-0f766e)](./hw/)

- **Interactive Web Interface:** <https://akulasairohit.github.io/mahesvara/>
- **ISCLS Demonstration Paper (2-page PDF):** [`paper/iscls2027_demo/mahesvara_iscls_demo.pdf`](./paper/iscls2027_demo/mahesvara_iscls_demo.pdf)
- **Complete Technical Architecture & Benchmark Reference:** [`PROJECT_SUMMARY.md`](./PROJECT_SUMMARY.md)

---

## Overview

**Māheśvara-10 / Māheśvara-6** is an open, deterministic binary phoneme representation and synthesizable Boolean logic (Verilog-2001 RTL) sandhi and morphology engine grounded directly in Pāṇini's 14 *Śivasūtras* (`mahesvara_sutrani.txt`) and *Aṣṭādhyāyī* (`ashtadhyayi/`).

1. **`Māheśvara-10` (10-bit In-Memory & Hardware Compute Word):**
   Encodes each Sanskrit phoneme as `[padānta:1 | nasal:1 | len:2 | base:6]` in exact 14-*Śivasūtra* order (`0..41` plus `43..49` *ayogavāhas*, *avagraha*, `NULL`, and Vedic `ळ`).
   - Short `अ` and long `आ` share `base = 0` (`A 1.1.9, 1.1.69`), reducing simple-vowel homogeneity (*ak* `0..4`) to `b_L == b_R`.
   - Every *pratyāhāra* (`A 1.1.71 ādir antyena sahetā`) compiles into bounded 6-bit range comparisons `(b >= L) && (b <= R)` with **zero lookup tables**.

2. **`Māheśvara-6` (6-bit Self-Framing Lossless Wire Codec):**
   Maps all 64 slots (`0..63`)—including Vedic *svara/kampa* accents (`॒, ॑, १, ३` in `59..62`) and zero-overhead `EOF_PAD = 63`—at **4 symbols per 3 bytes** (`O(1)` bit indexing):
   - **Accented *Ṛgveda* (*VedaWeb*, 21,124 *Saṃhitā* + *Padapāṭha* texts):** **100.000% lossless** (`3.17 MB → 0.92 MB` in *Saṃhitā*, **70.9% smaller** than UTF-8; **25.3% smaller** than `SLP1`).
   - **Digital Corpus of Sanskrit (*DCS*, 271 works, 770,070 valid sentences, 5.80M words):** **100.000% lossless** (`95.76 MB → 27.25 MB`, **71.5% smaller** than UTF-8; **24.2% smaller** than 8-bit `SLP1`).
   - **Universal Dependencies (`UD_Sanskrit-UFAL` & `UD_Sanskrit-Vedic`):** **100.000% lossless** across all 230 Classical (`71.1%` smaller) and 25,522 valid Vedic (`71.2%` smaller) sentences.

3. **Combinational Verilog RTL Core & Mechanized Verification:**
   - **Stage 1 *Svara-sandhi* (`hw/panini_sandhi_core.v`, 1,746 2-input gates):** Resolves *utsarga–apavāda* precedence via combinational inhibition (`win_87 = raw_87 & ~win_101 & ~win_88`).
   - **Stage 2 *Tripādī* (`hw/panini_tripadi_core.v`, 1,991 gates):** Enforces `A 8.2.1` (*pūrvatrāsiddham*) as a 1-way feed-forward pipeline (`8.2.39 → 8.4.40 → 8.4.41 → 8.4.55`), sweeping 179,103 *Ṛgveda* junctions in **5.70 ms** (**31.4M junctions/s** in Verilator C++ RTL; **$2^{20} / 2^{20}$ exact RTL–Python agreement**).
   - **57 Lean 4 Kernel Theorems (`0 sorry`, `0` custom axioms)** across 15 modules (`lean/PaniniProofs/`) + exhaustive $2^{20}$ Z3 bit-vector proofs (`verify/verify_z3.py`) + **1,131 / 1,131 (100%)** core paradigm parity against `vidyut-prakriya`.

---

## Quick Reproduction

```bash
# 1. Machine-check all 57 Lean 4 theorems (0 sorry, 0 custom axioms)
cd lean && lake build && cd ..

# 2. Exhaustive Z3 solver & Verilator 2^20 RTL == Python equivalence checks
python3 verify/verify_z3.py
python3 verify/verify_rtl_equivalence.py

# 3. Run Icarus Verilog self-checking RTL testbenches
iverilog -g2005 -Wall -o /tmp/s1 hw/panini_sandhi_core.v hw/tb_panini_sandhi_core.v && vvp /tmp/s1
iverilog -g2005 -Wall -o /tmp/s2 hw/panini_tripadi_core.v hw/tb_panini_tripadi_core.v && vvp /tmp/s2
iverilog -g2005 -Wall -o /tmp/s3 hw/pingala_prosody_core.v hw/tb_pingala_prosody_core.v && vvp /tmp/s3
rm -f /tmp/s1 /tmp/s2 /tmp/s3

# 4. Run hardware & corpus benchmarks
python3 verify/benchmark_hardware.py
python3 verify/test_rigveda_full.py
```

*(External corpora for `verify/benchmark_dcs_corpus.py` and `verify/benchmark_ud_sanskrit.py` can be cloned directly from [`OliverHellwig/sanskrit`](https://github.com/OliverHellwig/sanskrit) into `corpora/dcs/` and [`UniversalDependencies/UD_Sanskrit-UFAL`](https://github.com/UniversalDependencies/UD_Sanskrit-UFAL) + [`UD_Sanskrit-Vedic`](https://github.com/UniversalDependencies/UD_Sanskrit-Vedic) into `corpora/ud_sanskrit/`.)*

---

## Citation

```bibtex
@inproceedings{akula2027mahesvara,
  author    = {Sai Rohit Chakrapani Akula},
  title     = {M{\=a}he{\'s}vara-10/6: A Formally Verified Binary Phoneme Representation and Combinational Boolean Sandhi Core for {S}anskrit},
  booktitle = {Proceedings of the 9th International Sanskrit Computational Linguistics Symposium (ISCLS)},
  year      = {2027}
}
```

# Section9: Māheśvara–Pāṇini–Piṅgala Boolean Hardware & Formal Verification Stack

**Section9** is a glass-box, zero-floating-point, deterministic hardware and formal-verification architecture for **Pāṇinian Sanskrit phonology/morphology** and **Piṅgala prosody**. Every phonetic class check, rule-conflict (*apavāda*) gate, prosodic weight scanner, and binary codec is grounded directly in primary Sanskrit sūtra texts, implemented in pure Boolean logic, emitted as synthesizable **Verilog-2001 RTL**, mechanically verified in **Lean 4** and **Z3**, and empirically validated across the complete **Ṛgveda** and **Bhagavad Gītā**.

---

## 1. Architectural Pillars

1. **Zero Floating-Point / Zero Hidden Weights:** Every core rule predicate, conflict-resolution gate, and rewrite multiplexer reduces to 2-input Boolean primitives (`NOT`, `AND`, `OR`, `XOR`, `MUX`) and small integer bitfields.
2. **Māheśvara Sūtra Phoneme Geometry (Layer 0):** Instead of 24-bit glyphic UTF-8 or alphabetically scrambled 8-bit ASCII (`SLP1` / `WX`), phonemes are indexed directly from the 14 *Māheśvara Sūtras* (`0..41`). Every Pāṇinian *pratyāhāra* (`1.1.71 ādir antyena sahetā`) compiles to a 2-comparator hardware range check `(base >= L) && (base <= R)`.
3. **Declarative Conflict Resolution (*Apavāda* & *Tripādī*):** Exception rules (*apavāda*) block general rules (*utsarga*) via combinational `AND-NOT` inhibitory wires rather than procedural backtracking. Pāṇini's `8.2.1 pūrvatrāsiddham` asymmetry is enforced structurally as an acyclic 1-way hardware pipeline with zero feedback edges.
4. **Mechanized Proof First:** Core invariants—mutual exclusion, *apavāda* dominance, 1-cycle termination, stage idempotence, and binary codec bijection—are proved in the **Lean 4** kernel (**57 theorems across 15 modules, zero `sorry`, zero custom axioms**) alongside **Z3** bit-vector `UNSAT` proofs. The synthesizable Verilog is checked against the Python reference models on **all 2^20 input pairs** (`verify/verify_rtl_equivalence.py`).

---

## 2. Canonical Primary Sources (Zero External Dictionaries)

All compilers, ROMs, and rule graphs parse raw classical texts directly from the workspace:

| Path | Source Text | Contents | Role in Stack |
| :--- | :--- | :--- | :--- |
| [`./mahesvara_sutrani.txt`](./mahesvara_sutrani.txt) | *Māheśvara Sūtras* (14 sūtras) | 42 unique base phonemes + *it*-markers | Defines the `0..41` Layer-0 phoneme ISA & *pratyāhāra* intervals |
| [`./ashtadhyayi/`](./ashtadhyayi) | Pāṇini's *Aṣṭādhyāyī* | 32 *pāda* files (**3,983 sūtras**) | 13-bit hardware sūtra addressing, typed DAG, phonological & morphological rules |
| [`./dhatupatha/`](./dhatupatha) | Pāṇinian *Dhātupāṭha* | 10 *gaṇa* files (**2,257 verbal roots**) | Compiled into an **8.45 KB** (`69,208`-bit) hardware Root ROM with *it-lopa* |
| [`./ganapatha/`](./ganapatha) | Pāṇinian *Gaṇapāṭha* | 26 lexical list files (**4,267 stems/avyayas**) | Ground-truth *sarvanāman*, *avyaya*, and nominal seed ROM |
| [`./pingala/`](./pingala) | Piṅgala's *Chandaḥśāstra* | 8 chapter files | Binary *Laghu/Guru* prosody, 3-bit *Gaṇas*, *Naṣṭa/Uddiṣṭa*, *Meru Prastāra*, 20 meters |
| [`./unadi/`](./unadi) | *Uṇādi Sūtras* | 5 *pāda* files | Derivational suffix reference |

---

## 3. Core Layer-0 Standard: `Māheśvara-10` & `Māheśvara-6`

Implemented in [`./src/mahesvara_isa.py`](./src/mahesvara_isa.py) and [`./src/pingala_core.py`](./src/pingala_core.py), and formally proved in [`./lean/PaniniProofs/MahesvaraCodec.lean`](./lean/PaniniProofs/MahesvaraCodec.lean).

### 3.1 `Māheśvara-10` In-Memory & Hardware Compute Register (10 Bits)

```text
  Bit:    [  9  ] [  8  ] [ 7 : 6 ] [  5 : 0  ]
  Field:  padānta  nasal    length     base_id
           (1b)    (1b)      (2b)       (6b)
```

- **`base_id [5:0]` (`0..41`):** Exact phoneme index in *Māheśvara* matrix order (`0..8` vowels *ac*, `9` *ha*, `10..13` semivowels *yaṇ*, `14..18` nasals *ñam*, `19..23` voiced aspirates *jhaṣ*, `24..28` voiced stops *jaś*, `29..41` unvoiced consonants *khar*; the duplicate `ह` at linear position `42` maps to `9`), plus specials (`43` *anusvāra*, `44` *visarga*, `45` *avagraha*, `46` `NULL`, `47` *jihvāmūlīya*, `48` *upadhmānīya*, `49` Vedic `ळ`).
- **`length [7:6]`:** `0` = *hrasva* (1 *mātrā*), `1` = *dīrgha* (2 *mātrās*), `2` = *pluta* (3 *mātrās*). Factoring vowel length out of `base_id` turns Pāṇini's *savarṇa* check (`1.1.69`) into a 6-bit equality check `L[5:0] == R[5:0]`.
- **`nasal [8]`:** `1` = *anunāsika* (`ँ`).
- **`padānta [9]`:** `1` = word-final phoneme boundary (`1.4.14 suptiṅantaṃ padam`).

### 3.2 `Māheśvara-6` Self-Framing Lossless Wire & AI-Tokenizer Codec (6 Bits, Exact 64 / 64 Table)

Packs **4 symbols (`4 × 6 = 24` bits) into 3 octets (`3 × 8 = 24` bits)** with $O(1)$ bit-offset random access and **zero-byte-overhead self-framing** (`EOF_PAD = 63`):

| 6-Bit Code Range | Count | Symbols Assigned |
| :--- | :---: | :--- |
| **`0..8`** | 9 | Base *Māheśvara* vowels: `अ(0), इ(1), उ(2), ऋ(3), ऌ(4), ए(5), ओ(6), ऐ(7), औ(8)` |
| **`9..13`** | 5 | Semivowels & `ह`: `ह(9), य(10), व(11), र(12), ल(13)` |
| **`14..18`** | 5 | Nasals (*ñam*): `ञ(14), म(15), ङ(16), ण(17), न(18)` |
| **`19..23`** | 5 | Voiced aspirates (*jhaṣ*): `झ(19), भ(20), घ(21), ढ(22), ध(23)` |
| **`24..28`** | 5 | Voiced unaspirated stops (*jaś*): `ज(24), ब(25), ग(26), ड(27), द(28)` |
| **`29..38`** | 10 | Unvoiced aspirates & stops: `ख(29), फ(30), छ(31), ठ(32), थ(33), च(34), ट(35), त(36), क(37), प(38)` |
| **`39..41`** | 3 | Sibilants (*śar*): `श(39), ष(40), स(41)` |
| **`42..45`** | 4 | Long simple vowels: `आ(42), ई(43), ऊ(44), ॠ(45)` |
| **`46..51`** | 6 | *Ayogavāhas* & Vedic lateral: `ं(46), ः(47), ऽ(48), ᳵ(49), ᳶ(50), ळ(51)` |
| **`52..58`** | 7 | Structural & prosodic modifiers: `SPACE(52), ।(53), ॥(54), \n(55), ँ(56), PLUTA(57), VBREAK(58)` |
| **`59..62`** | 4 | **Vedic *Svara* & *Kampa*:** `॒ Anudātta(59), ॑ Svarita(60), १ Kampa-1(61), ३ Kampa-3(62)` |
| **`63`** | 1 | **`EOF_PAD` (`6'b111111`):** Self-framing end-of-stream marker when `N % 4 == 3` |
| **Total** | **64 / 64** | **100% 6-bit code-space utilization; 0 external framing metadata bytes** |

---

## 4. Synthesizable Verilog-2001 Hardware RTL (`./hw/`)

All **14 RTL modules** pass strict `verilator --lint-only -Wall` checks with **zero inferred latches, zero combinational loops, and zero width mismatches**, backed by **3 self-checking testbenches**:

| Module | File | Function & Pāṇinian / Piṅgala Grounding | Gate / Silicon Footprint |
| :--- | :--- | :--- | :--- |
| **Top 3-Stage Pipeline** | [`./hw/panini_top_pipeline.v`](./hw/panini_top_pipeline.v) | Unified streaming wire-up: Stage 1 Svara → Stage 2 Tripādī → Stage 3 Piṅgala | **4,146 2-in gates** (~21,392T / ~691 6-LUTs) |
| **Stage 1: Svara-Sandhi** | [`./hw/panini_sandhi_core.v`](./hw/panini_sandhi_core.v) | `6.1.77, 6.1.78, 6.1.87, 6.1.88, 6.1.101, 6.1.109` + explicit *apavāda* inhibition | **1,746 2-in gates** (~8,860T / ~291 6-LUTs) |
| **Stage 2: Tripādī Hal-Sandhi** | [`./hw/panini_tripadi_core.v`](./hw/panini_tripadi_core.v) | `8.2.1` 1-way feed-forward: `8.2.39` → `8.4.40` → `8.4.41` → `8.4.55` | **1,991 2-in gates** (~10,426T / ~332 6-LUTs) |
| **Stage 3: Piṅgala Prosody** | [`./hw/pingala_prosody_core.v`](./hw/pingala_prosody_core.v) | 3-phoneme sliding window *Laghu/Guru* scanner (incl. Vedic `ळ` `49`) | **409 2-in gates** (~2,106T / ~69 6-LUTs) |
| **Visarga-Sandhi Core** | [`./hw/panini_visarga_core.v`](./hw/panini_visarga_core.v) | One-hot Visarga combinational core (`6.1.113–114, 8.2.66, 8.3.15–34`) | Synthesizable combinational RTL |
| **Ṣatva Core** | [`./hw/panini_satva_core.v`](./hw/panini_satva_core.v) | `8.3.59 ādeśapratyayayoḥ` (`स → ष` after *iṇ-ku*) | Synthesizable combinational RTL |
| **Piṅgala 20-Meter ROM** | [`./hw/pingala_meter_rom.v`](./hw/pingala_meter_rom.v) | 20 canonical *sama-vṛtta* meters (`Chandaḥśāstra` Ch. 6–7) + `padānte guru` | Synthesizable combinational ROM |
| **Adhyāya 1 Header** | [`./hw/panini_adhyaya1_header.v`](./hw/panini_adhyaya1_header.v) | *Vṛddhi/Guṇa* (`1.1.1–2`), *It-lopa* (`1.3.3–4`), *Laghu/Guru* (`1.4.10–12`) | Synthesizable combinational RTL |
| **Adhyāya 2 Vibhakti** | [`./hw/panini_adhyaya2_vibhakti.v`](./hw/panini_adhyaya2_vibhakti.v) | `2.3.1 anabhihite` *Kāraka → Vibhakti* mapper with 1-bit Active/Passive wire | Synthesizable combinational RTL |
| **Pāda 3.1 Vikaraṇa** | [`./hw/panini_pada3_1_vikarana.v`](./hw/panini_pada3_1_vikarana.v) | 10-*Gaṇa* class affix selector + `3.1.67` passive *yak* override | Synthesizable combinational RTL |
| **Pāda 3.2 Lakāra** | [`./hw/panini_pada3_2_tense.v`](./hw/panini_pada3_2_tense.v) | Time/aspect *Lakāra* selector (`3.2.111, 3.2.115, 3.2.123`) | Synthesizable combinational RTL |
| **Pāda 3.3–3.4 Core** | [`./hw/panini_pada3_3_4_core.v`](./hw/panini_pada3_3_4_core.v) | 18-*Tiṅ* decoder, *Sārvadhātuka* partition, `7.1.37` *Lyap/Ktvā* + `6.1.71` *Tuk*, *Abhyāsa* reducer | Synthesizable combinational RTL |
| **Adhyāya 4–5 SuP Core** | [`./hw/panini_adhyaya4_5_sup.v`](./hw/panini_adhyaya4_5_sup.v) | 21-*SuP* decoder, `4.1.4–5` feminine gate, 3-way stem-grade partition (`1.1.43/1.4.17–18`), `6.4.137`, `7.1.14–15` pronoun gate | Synthesizable combinational RTL |
| **Adhyāya 6–7 iṬ Core** | [`./hw/panini_adhyaya6_7_it.v`](./hw/panini_adhyaya6_7_it.v) | `7.2.35` *Seṭ* vs. `7.2.10` *Aniṭ* `iṬ`-augment gate | Synthesizable combinational RTL |
| **RTL Testbenches (×3)** | [`./hw/tb_panini_sandhi_core.v`](./hw/tb_panini_sandhi_core.v), [`./hw/tb_panini_tripadi_core.v`](./hw/tb_panini_tripadi_core.v), [`./hw/tb_pingala_prosody_core.v`](./hw/tb_pingala_prosody_core.v) | Self-checking Verilog-2001 simulation suites (`iverilog` + `vvp`) | All **PASS**; **0 / 20,000** 30-bit Verilator fuzz diffs |

---

## 5. Compilers, Morphology & Boolean Engines (`./src/`)

- **Full 32-Pāda Typed Rule Graph ([`./src/rule_graph.py`](./src/rule_graph.py) & 8 Adhyāya/Pāda Compilers):**
  Indexes all **3,983 sūtras** into unique 13-bit hardware addresses (`[3b adhyāya | 2b pāda | 8b sūtra]`) connected by **3,780 typed edges** (`ANUVRITTI`, `ADHIKARA`, `SAMJNA`, `APAVADA`, `TRIPADI_SEQ`), verified cycle-free with strict `8.2.1` Tripādī isolation.
- **Dhātupāṭha Root ROM ([`./src/dhatupatha_rom.py`](./src/dhatupatha_rom.py)):**
  Compiles all **2,257 verbal roots** across 10 *gaṇas* with *it-lopa* stripping (`1.3.2–9`) into **69,208 bits (8.45 KB)** (~1 FPGA BRAM). Packing finite verbs as 15-bit `(root_id, puruṣa, vacana)` tuples ([`./src/tinanta_pipeline.py`](./src/tinanta_pipeline.py)) achieves **-86.4% lossless grammar compression** vs. UTF-8.
- **17-Class *Subanta* & 6-Paradigm *Sarvanāman* Engine ([`./src/subanta_core.py`](./src/subanta_core.py), [`./src/full_subanta_engine.py`](./src/full_subanta_engine.py)):**
  Declines vowel stems (`a_masc, a_neut, aa_fem, i_masc, u_masc, ii_fem, uu_fem`), *ṛ*-stems (`r_agent, r_kin`), consonant stems (`an_masc` with `6.4.134/137` `राज्ञा` vs. `आत्मना`, `an_neut` `नाम्ना` vs. `कर्मणा`, `as_neut`, `as_masc`, `at_masc`, `mat_masc`, `in_masc`, dynamic `stop_c` `मरुत्/वाच् → वाक्/वाग्भिः/वाक्षु`), and pronouns (`सर्व, तद्, अस्मद्, युष्मद्`) with automatic `8.4.1–2` *Ṇatva* and `8.3.59` *Ṣatva*.
- **10-Suffix *Kṛdanta* & Expanded *Tiṅanta* Engines ([`./src/krdanta_engine.py`](./src/krdanta_engine.py), [`./src/full_tinanta_engine.py`](./src/full_tinanta_engine.py)):**
  Covers 10 *kṛt* suffixes (`क्त, क्तवतु, क्त्वा, ल्यप्, तुमुन्, तृच्, तव्य, अनीय, शतृ, शानच्`), all 10 verbal *gaṇas*, 5 core *lakāras* with `7.3.77–78` stem overrides (`गच्छति, तिष्ठति, पश्यति, पिबति`), 9-form *Liṭ* perfect reduplication (`बभूव, चकार, जगाम, उवाच`), 9-form irregular *Laṭ* (`अस्, कृ, हन्, दा`), and *San* desideratives (`बुभूषति, चिकीर्षति, जिज्ञासते...`).
- **Sandhi Collision Analysis ([`./src/sandhi_collisions.py`](./src/sandhi_collisions.py)):**
  Builds the exact preimage classes of the *Svara*, *Hal/Tripādī*, and *Visarga* Boolean cores over the explicit finite phoneme domain (maximum fan-in `72` pairs / `7` bits, `8` / `3` bits, `4` / `2` bits) and reports how many junctions of a real corpus are many-to-one (`24.02%` of `5,011,930` DCS junctions; `23.1%` and `29.4%` on the two UD treebanks).
- **Zero-Dictionary Constellation Stem Bootstrapper ([`./src/stem_bootstrapper.py`](./src/stem_bootstrapper.py), [`./src/reverse_sandhi.py`](./src/reverse_sandhi.py)):**
  Seeded exclusively from [`./ganapatha/`](./ganapatha) and [`./dhatupatha/`](./dhatupatha), discovers and forward-certifies nominal stems from raw texts using multi-case paradigm constellation scoring until reaching a mathematical fixed point.
- **Piṅgala Combinatorics & Meter Classifier ([`./src/pingala_core.py`](./src/pingala_core.py), [`./src/meter_classifier.py`](./src/meter_classifier.py)):**
  Implements *Naṣṭa / Uddiṣṭa* binary indexing (`8.24–27`), *Saṅkhyā* fast $2^n$ (`8.28–31`), *Meru Prastāra* enumerative coding (`8.34`), and 20 classical *sama-vṛtta* bitmask comparators.

---

## 6. Mechanized Formal Proofs (`./lean/` — 15 Modules, 57 Theorems, 0 `sorry`)

Audited via `#print axioms` in [`./lean/PaniniProofs.lean`](./lean/PaniniProofs.lean) (`lake build` — **18 / 18 jobs green, zero `sorryAx`, zero custom axioms**). The Lean modules are hand-written models of the same rules implemented in `./src/` and `./hw/`; the Verilog is tied to the Python reference by exhaustive equivalence over all 2^20 inputs (`verify/verify_rtl_equivalence.py`), not by code extraction.

| Lean 4 Module | Key Kernel-Checked Theorems Proved |
| :--- | :--- |
| [`./lean/PaniniProofs/MahesvaraCodec.lean`](./lean/PaniniProofs/MahesvaraCodec.lean) | `Māheśvara-10` 10-bit bijection, `Māheśvara-6` $64^4 \leftrightarrow 256^3$ block bijection, zero-overhead `EOF_PAD = 63` self-framing tail recovery |
| [`./lean/PaniniProofs/SandhiCore.lean`](./lean/PaniniProofs/SandhiCore.lean) | Strict 1-of-6 mutual exclusion, full `(ac, ac)` vowel coverage, *apavāda* blocking, 1-cycle fixed-point termination |
| [`./lean/PaniniProofs/TripadiCore.lean`](./lean/PaniniProofs/TripadiCore.lean) | Stage idempotence (`8.2.39, 8.4.40, 8.4.41, 8.4.55`), *ścutva/ṣṭutva* disjointness, classical derivations |
| [`./lean/PaniniProofs/VisargaCore.lean`](./lean/PaniniProofs/VisargaCore.lean) | Pairwise disjointness across all 7 Visarga branches + classical test cases |
| [`./lean/PaniniProofs/RuleGraph.lean`](./lean/PaniniProofs/RuleGraph.lean) | General `apavada_blocks_general`, global `rule_graph_unique_winner` meta-theorem, 2-gate 13-bit Tripādī address detector |
| [`./lean/PaniniProofs/PingalaCore.lean`](./lean/PaniniProofs/PingalaCore.lean) | `uddista_nasta_inv`, `nasta_uddista_inv`, `sankhya_eq_pow2`, `meru_diag` |
| [`./lean/PaniniProofs/MeterClassifier.lean`](./lean/PaniniProofs/MeterClassifier.lean) | Pairwise disjointness of all 20 canonical meters, 1-bit Hamming distance of *Indravajrā* vs. *Upendravajrā* |
| [`./lean/PaniniProofs/Adhyaya1Core.lean`](./lean/PaniniProofs/Adhyaya1Core.lean) | *Vṛddhi/Guṇa* disjointness, `1.1.10` vowel/consonant non-*savarṇa*, `1.3.4` *vibhakti* block on `1.3.3`, *Laghu/Guru* partition |
| [`./lean/PaniniProofs/Adhyaya2Core.lean`](./lean/PaniniProofs/Adhyaya2Core.lean) | `1..7` *vibhakti* bounds, `2.3.1` *abhihita → prathamā* override, 1-bit Active/Passive voice duality |
| [`./lean/PaniniProofs/Pada3_1Core.lean`](./lean/PaniniProofs/Pada3_1Core.lean) & [`Pada3_2Core.lean`](./lean/PaniniProofs/Pada3_2Core.lean) | Passive *yak* override, active *vikaraṇa* bijection, *Lakāra* one-hot uniqueness |
| [`./lean/PaniniProofs/Pada3_3_4Core.lean`](./lean/PaniniProofs/Pada3_3_4Core.lean) | 18-*Tiṅ* injectivity, *Sārvadhātuka/Ārdhadhātuka* partition, `7.1.37` *Lyap* blocking *Ktvā*, `6.1.71` *Tuk* gate, *Abhyāsa* idempotence |
| [`./lean/PaniniProofs/Adhyaya4_5Core.lean`](./lean/PaniniProofs/Adhyaya4_5Core.lean) | 21-*SuP* injectivity, exact 3-way consonant stem-grade partition (`1.1.43 / 1.4.17 / 1.4.18`), `7.1.14` pronoun *apavāda*, `6.4.137` cluster gate |
| [`./lean/PaniniProofs/Adhyaya6_8Core.lean`](./lean/PaniniProofs/Adhyaya6_8Core.lean) & [`StemBootstrap.lean`](./lean/PaniniProofs/StemBootstrap.lean) | `7.2.10` *Aniṭ* blocking `iṬ`, `8.3.59` *Ṣatva* idempotence, stem-bootstrapping monotonicity, soundness, and fixed-point stability |

---

## 7. Empirical Corpus & Head-to-Head Benchmark Summary (`./verify/`)

### 7.1 Self-Framing `Māheśvara-6` Lossless Compression (Vedic *Ṛgveda* + Full 271-Work DCS)
- **Digital Corpus of Sanskrit — DCS ([`./verify/benchmark_dcs_corpus.py`](./verify/benchmark_dcs_corpus.py), Oliver Hellwig 2010–2024, 271 works, 16,051 chapters, 5,801,761 words):**
  - **`770,070 / 770,070` (`100.000%` exact zero-metadata round-trip)** across all valid Sanskrit sentences spanning Classical Kāvya (`189,872` sents, `-71.55%`), Epics *Mahābhārata/Rāmāyaṇa* (`218,855` sents, `-71.24%`), Vedic/Brāhmaṇa/Upaniṣad (`151,783` sents, `-71.85%`), Purāṇa/Āgama (`126,751` sents, `-71.46%`), Āyurveda/Science *Caraka/Suśruta/AHS* (`49,788` sents, `-71.91%`), and Buddhist/Darśana/Vyākaraṇa (`33,021` sents, `-71.53%`).
  - **Total DCS Wire Size:** **`27.25 MB`** (`Māheśvara-6`) vs. **`95.76 MB`** UTF-8 Devanāgarī (**`-71.54%`**), **`45.94 MB`** native DCS UTF-8 IAST (**`-40.68%`**), and **`35.96 MB`** 8-bit ASCII `SLP1` (**`-24.21%`**).
  - **Many-to-One Sandhi Collision Rate on DCS (`./src/sandhi_collisions.py`):** across `5,011,930` in-domain human-annotated `Unsandhied` junctions (`2,806,066` *Svara*, `1,365,356` *Hal/Tripādī*, `840,508` *Visarga*), `1,204,090` (`24.02%`) are many-to-one, i.e. the surface junction does not uniquely determine the input pair; the maximum fan-in is `72` pairs (`7` bits) for *Svara*, `8` (`3` bits) for *Hal*, and `4` (`2` bits) for *Visarga*.
  - **Automated Corpus Hygiene Discovery:** Phonemic validation automatically isolated `874` philological lacuna notes, `1,038` legacy Hangul PUA codepoints (`U+FFB0–FFB2` encoding `ॐ/ऌ/ॡ`), `1` OCR typo (`rudḥādibhyaḥ` in *Kāśikāvṛtti*), and transliterator `oṃ → ॐ` / *pluta* hiatus bugs.
- **Universal Dependencies Sanskrit Treebanks — `UD_Sanskrit-UFAL` & `UD_Sanskrit-Vedic` ([`./verify/benchmark_ud_sanskrit.py`](./verify/benchmark_ud_sanskrit.py)):**
  - **`UD_Sanskrit-UFAL` (UoH *Saṃsādhanī* / UFAL Prague — Native Devanāgarī):** **`230 / 230` (`100.000%` exact)** sentences (`1,843` tokens; `27.31 KB` UTF-8 → **`7.91 KB`** `Māheśvara-6`, **`-71.05%`** vs. UTF-8, `-24.2%` vs. `SLP1`) and `1,418` sandhi junctions (`23.1%` many-to-one); automatically caught `1` Dravidian short-`e` `U+0946` (`मित्रभॆद`) keyboard slip and `4` ASCII-apostrophe *avagraha* slips.
  - **`UD_Sanskrit-Vedic` (`train` + `dev` + `test` — Cologne / Zurich):** **`25,522 / 25,522` (`100.000%` exact)** valid Vedic sentences (`206,440` tokens; `3.12 MB` UTF-8 → **`0.90 MB`** `Māheśvara-6`, **`-71.19%`** vs. UTF-8, `-24.4%` vs. `SLP1`) and `175,406` sandhi junctions (`29.4%` many-to-one); caught `95` inherited Hangul `U+FFB1` bugs.
- **Accented *Ṛgveda Saṃhitā* (`10,562` mantras):** **`10,562 / 10,562` (`100.000%` exact round-trip)** with zero external metadata (`3.02 MB` UTF-8 → **`0.88 MB`** `Māheśvara-6`, **`-70.9%`** vs. UTF-8; `-43.7%` smaller than per-mantra `zlib -9`'s `1.56 MB`).
- **Accented *Ṛgveda Padapāṭha* (`10,562` mantras):** **`10,562 / 10,562` (`100.000%` exact round-trip)**.
- **Bhagavad Gītā (`672` clean verses; `29` corrupted-Unicode source typos flagged):** **`672 / 672` (`100.00%` exact round-trip)** (`161,611 B` UTF-8 → **`46,463 B`**, **`-71.3%`** vs. UTF-8; **2.61× shorter token sequences** for AI/Transformers).

### 7.2 Head-to-Head vs. Ambuda `vidyut` v0.4.0 (Compiled Rust, MIT — [`./verify/benchmark_vs_vidyut.py`](./verify/benchmark_vs_vidyut.py))
- **Morphological Parity (1,131 Forms):** **100.00% exact match** across 39 *Subanta/Sarvanāman* stems (`936 / 936`), 8 *Kṛt* suffixes × 12 roots (`96 / 96`), *Liṭ* perfects (`36 / 36`), *San* desideratives (`8 / 8`), 5 *Lakāras* (`45 / 45`), and 10 *Gaṇas* (`10 / 10`).
- **Hardware Throughput:**
  - Forward phonology on all **179,103 *Ṛgveda* junctions:** **5.70 ms** (**31.4 Million junctions/sec** in Verilator C++ RTL).
  - Prosody scansion across **672 *Bhagavad Gītā* verses (`22,223` syllables):** **1.52 ms** (**442,525 verses/sec** in Verilator RTL vs. `288.34 ms` / `2,331 verses/sec` in `vidyut-chandas` Rust — **~190× faster**, **100.00%** syllable-count agreement).
- **Memory & Storage Footprint:** **8.45 KB** *Dhātupāṭha* ROM + **40.88 KB** *Gītā+Gaṇapāṭha* 6-bit Stem ROM vs. **77.35 MB** `vidyut` data bundle (**>1,580× smaller**).
- **Calibrated Scope Boundary:** Software engines like `vidyut-prakriya` (2,000+ imperative Rust rules) still lead on rare long-tail derivations (*Luṅ* s-aorists `अनैषीत्`, *Yaṅ* intensives `बोभूयते`, genealogical *Taddhitas* `औपगवः`) and blind segmentation of untagged legacy manuscripts.

### 7.3 Scholarly Ground-Truth Validation vs. VedaWeb ([`./verify/test_vedaweb_ground_truth.py`](./verify/test_vedaweb_ground_truth.py))
- **95.41% exact stanza syllable match** (`10,068 / 10,552` stanzas) against Aufrecht's Latin *Ṛgveda* text using the 409-gate prosody scanner, quantitatively capturing van Nooten & Holland's metrical restoration (`31.7% → 86.5%` canonical Vedic meter fit).
- **Zero-dictionary stem bootstrapping** covers **80.9%** of Zurich/Grassmann's `19,231` distinct nominal/pronoun surface forms across the *Ṛgveda*, matching **10,000** token-level Grassmann lemmas (`47.3%`) without any external lexicon.

---

## 8. Reproducing All Proofs & Benchmarks

```bash
# 1. Verify all 57 Lean 4 theorems (zero sorry, zero custom axioms)
cd lean && lake build PaniniProofs && cd ..

# 2. Verify Z3 SMT 2^20 bit-vector mutual exclusion & vowel completeness
python3 verify/verify_z3.py

# 2b. Verify the synthesizable Verilog == Python reference on all 2^20 (left, right) inputs (needs verilator)
python3 verify/verify_rtl_equivalence.py

# 3. Verify all 32 Padas (3,983 sutras, 3,780 typed DAG edges) & emit Verilog
python3 verify/verify_all_32_padas.py

# 4. Run Verilog-2001 RTL testbenches (Icarus Verilog)
iverilog -g2005 -Wall -o /tmp/sim_svara hw/panini_sandhi_core.v hw/tb_panini_sandhi_core.v && vvp /tmp/sim_svara
iverilog -g2005 -Wall -o /tmp/sim_trip  hw/panini_tripadi_core.v hw/tb_panini_tripadi_core.v && vvp /tmp/sim_trip
iverilog -g2005 -Wall -o /tmp/sim_ping  hw/pingala_prosody_core.v hw/tb_pingala_prosody_core.v && vvp /tmp/sim_ping
rm -f /tmp/sim_svara /tmp/sim_trip /tmp/sim_ping

# 5. Run hardware gate/transistor benchmark, corpus suites, and Vidyut head-to-head
python3 verify/benchmark_hardware.py
python3 verify/test_bhagavad_gita.py
python3 verify/test_vedaweb_ground_truth.py
python3 verify/benchmark_vs_vidyut.py
python3 verify/benchmark_dcs_corpus.py
python3 verify/benchmark_ud_sanskrit.py
```

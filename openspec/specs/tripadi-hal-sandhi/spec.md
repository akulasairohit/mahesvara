# Specification: Stage 2 Tripādī Hal-Sandhi Pipeline (`tripadi-hal-sandhi`)

## Purpose
Implement the strictly ordered, 1-way acyclic *Tripādī* (`8.2–8.4`) Hal-Sandhi hardware pipeline enforcing `8.2.1 pūrvatrāsiddham`, grounded in `ashtadhyayi/8.2.txt` and `ashtadhyayi/8.4.txt`, with synthesizable Verilog RTL and Lean 4 kernel-verified proofs.

## Covered Sūtras (Strict Topological Order)
1. `8.2.1` — `पूर्वत्रासिद्धम्` (architectural 1-way pipeline barrier: stage `i+1` never feeds back to stage `i`)
2. `8.2.39` — `झलां जशोऽन्ते` (word-final *jhal* -> voiced unaspirated *jaś*: `क/ख/ग/घ -> ग`, `च/छ/ज/झ -> ज`, `ट/ठ/ड/ढ -> ड`, `त/थ/द/ध -> द`, `प/फ/ब/भ -> ब`)
3. `8.4.40` — `स्तोः श्चुना श्चुः` (dental `स, त-वर्ग` before palatal `श, च-वर्ग` -> palatal `श, च-वर्ग`)
4. `8.4.41` — `ष्टुना ष्टुः` (dental `स, त-वर्ग` before retroflex `ष, ट-वर्ग` -> retroflex `ष, ट-वर्ग`)
5. `8.4.55` — `खरि च` (*jhal* before unvoiced *khar* -> unvoiced unaspirated *car*: `क, च, ट, त, प`)

## Requirements

### Requirement: Acyclic 4-Stage Pipeline Enforcing 8.2.1
Each stage MUST transform the 10-bit `(left, right)` phoneme bus strictly in order:
`in -> Stage_8_2_39 -> Stage_8_4_40 -> Stage_8_4_41 -> Stage_8_4_55 -> out`
with zero feedback loops.

#### Scenario: Classical Hal-Sandhi Derivations
- `वाक् + ईशः` -> `8.2.39` -> `वागीशः`
- `जगत् + ईशः` -> `8.2.39` -> `जगदीशः`
- `षट् + आननः` -> `8.2.39` -> `षडाननः`
- `सत् + चित्` -> `8.2.39` (`त् -> द्`) -> `8.4.40` (`द् -> ज्`) -> `8.4.55` (`ज् -> च्`) -> `सच्चित्`
- `तत् + टीका` -> `8.2.39` (`त् -> द्`) -> `8.4.41` (`द् -> ड्`) -> `8.4.55` (`ड् -> ट्`) -> `तट्टीका`
- `उद् + पन्नः` -> `8.4.55` (`द् -> त्`) -> `उत्पन्नः`

### Requirement: Lean 4 Kernel-Checked Guarantees
`lean/PaniniProofs/TripadiCore.lean` MUST prove (with zero `sorry`):
- Strict determinism of the 4-stage *Tripādī* pipeline
- Idempotence of each individual stage (`stage(stage(x)) == stage(x)`)
- Exact preservation of `right` (only `left` undergoes assimilation/voicing/devoicing)
- Exact correctness on all classical *Hal-Sandhi* derivations above

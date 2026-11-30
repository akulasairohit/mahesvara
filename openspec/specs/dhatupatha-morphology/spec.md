# Specification: Dhātupāṭha Root ROM, It-Lopa & Tiṅanta Pipeline (`dhatupatha-morphology`)

## Purpose
Compile all 10 *gaṇas* of `dhatupatha/01.txt–10.txt` into a hardware Root ROM on the Layer 0 10-bit *Māheśvara* bus, implement Adhyāya 1 *It-Lopa* (`1.3.2–1.3.9`), and run an end-to-end 3-stage *Bhvādi* (`Gaṇa 1`) *Laṭ* present-tense *Tiṅanta* generator through Stage 1 (Svara-Sandhi), Stage 2 (*Tripādī*), and Stage 3 (Piṅgala Prosody).

## Requirements

### Requirement: Full 10-Gaṇa Dhātupāṭha Root ROM
The ROM compiler MUST parse all 10 files (`dhatupatha/01.txt`–`10.txt`), assign each root an 11-bit `root_id` (`0..2047`), 4-bit `gana` (`1..10`), apply *It-Lopa* (`1.3.2` nasalized vowel deletion -> sets `is_atmanepada` / `is_ubhayapada` voice flag), and store the clean Layer 0 phoneme bit-vector.

### Requirement: End-to-End 3-Stage Tiṅanta (`laṭ`) Pipeline
Given a 15-bit grammar tuple `(root_id[11b] | purusa[2b] | vacana[2b])`:
1. **Stage 0 (ROM + It-Lopa):** Fetch root from `dhatupatha` ROM and select *Parasmaipada* or *Ātmanepada* *tiṅ* suffix.
2. **Stage 1 (*Sapādasaptādhyāyī*):** Insert *śap* (`अ`, `3.1.68`), apply `7.3.84` *guṇa* to final `ik` vowel (`भू -> भो`, `नी -> ने`, `स्मृ -> स्मर्`), apply `7.3.101` (*ato dīrgho yañi* before `व/म`), and run our verified **Stage 1 Svara-Sandhi Core** (`6.1.78`, `6.1.97` *ato guṇe*).
3. **Stage 2 (*Tripādī*):** Run `8.2.66` / `8.3.15` final `स् -> ः` (*visarga*) and `panini_tripadi_core`.
4. **Stage 3 (Piṅgala Prosody):** Emit the exact *Laghu/Guru* bitstring of the inflected verb.

#### Scenario: Canonical Bhvādi Laṭ Paradigms
- `भू` (`root_id=0`): `भवति, भवतः, भवन्ति, भवसि, भवथः, भवथ, भवामि, भवावः, भवामः`
- `एधँ` (`root_id=1`, *ātmanepada*): `एधते, एधेते, एधन्ते, एधसे, एधेथे, एधध्वे, एधे, एधावहे, एधामहे`
- Grammar-based compression: 15 bits (< 2 bytes) per inflected Sanskrit verb vs. ~18–24 bytes in UTF-8 (~90% lossless reduction).

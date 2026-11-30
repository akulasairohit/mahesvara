# Specification: Māheśvara Phoneme ISA (`mahesvara-isa`)

## Purpose
Define a lossless, fixed-width 10-bit Boolean phoneme representation derived directly from `mahesvara_sutrani.txt`, enabling every Pāṇinian *Pratyāhāra* (`1.1.71`) to compile into a combinational hardware range comparator.

## Requirements

### Requirement: 10-Bit Phoneme Register Format
Every phoneme slot in hardware MUST be represented as a 10-bit word:
- `bits [5:0]` (`base`, 6 bits): Linear index `0..42` from `mahesvara_sutrani.txt` (42 unique phonemes + duplicate `ह`, excluding the 14 *it* markers). Special non-Māheśvara symbols occupy `43..46`:
  - `43`: *anusvāra* (`ं`)
  - `44`: *visarga* (`ः`)
  - `45`: *avagraha* (`ऽ`)
  - `46`: `NULL` / empty slot
- `bits [7:6]` (`len`, 2 bits): Vowel quantity:
  - `00`: short (*hrasva*) / consonant default
  - `01`: long (*dīrgha*)
  - `10`: protracted (*pluta*)
- `bit [8]` (`nasal`, 1 bit): `1` for *anunāsika*, `0` otherwise.
- `bit [9]` (`padanta`, 1 bit): `1` if the phoneme is at a word boundary (*padānta*), `0` otherwise.

#### Scenario: Savarṇa vowels share identical base index
- **GIVEN** short `अ` (`base=0, len=00`) and long `आ` (`base=0, len=01`)
- **WHEN** comparing their *savarṇa* vowel class (`1.1.69`)
- **THEN** `(a.base == b.base)` evaluates to `1` using a 6-bit `XNOR` equality gate.

### Requirement: Automatic Pratyāhāra Compilation
The ISA compiler MUST parse `mahesvara_sutrani.txt` directly and compute the `[L, R]` base index interval for any valid *Pratyāhāra* `(start_phoneme, it_marker)`.

#### Scenario: Core vowel Pratyāhāras
- **WHEN** compiling `ac`, `ak`, `ik`, `ec`, `eṅ`, `yaṇ` from `mahesvara_sutrani.txt`
- **THEN** the intervals MUST resolve to:
  - `ac`: `[0, 8]` (`अ इ उ ऋ ऌ ए ओ ऐ औ`)
  - `ak`: `[0, 4]` (`अ इ उ ऋ ऌ`)
  - `ik`: `[1, 4]` (`इ उ ऋ ऌ`)
  - `ec`: `[5, 8]` (`ए ओ ऐ औ`)
  - `eṅ`: `[5, 6]` (`ए ओ`)
  - `yaṇ`: `[10, 13]` (`य व र ल`)

#### Scenario: Duplicate `ह` handling
- **GIVEN** `ह` appears at index `9` (sūtra 5) and index `41` (sūtra 14)
- **WHEN** canonicalizing `ह` to `base = 9`
- **THEN** any *Pratyāhāra* whose interval includes `41` (such as `jhal`, `śal`, `val`, `hal`) MUST evaluate `(base >= L AND base <= R) OR (base == 9)`.

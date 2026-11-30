# Specification: Piṅgala Prosody & Combinatorial Compression Core (`pingala-prosody-codec`)

## Purpose
Implement a pure-Boolean prosody co-processor and lossless combinatorial compression engine grounded in `pingala/1.txt` and `pingala/8.txt`, reading directly off the Layer 0 10-bit *Māheśvara* Phoneme Bus (`mahesvara-isa`).

## Ground-Truth Sūtras
- `pingala/1.txt` (`1.1–1.14`): 8 3-bit *gaṇas* (`m, y, r, s, t, j, bh, n`) and *Guru/Laghu* (`1`/`0`) syllable weight definitions.
- `pingala/8.txt` (`8.20–8.35`):
  - *Naṣṭa* (`8.24–8.25`): `लर्धे` / `सैके ग्` (index -> binary meter)
  - *Uddiṣṭa* (`8.26–8.27`): `प्रतिलोमगणं द्विर्लाद्यम्` / `ततोग्येकं जह्यात्` (binary meter -> index)
  - *Saṅkhyā* (`8.28–8.31`): `द्विरर्धे` / `रूपे शून्यम्` / `द्विः शून्ये` / `तावदर्धे तद्गिणितम्` (fast `2^n`)
  - *Meru Prastāra* (`8.34`): `परे पूर्णम्` (Pascal's triangle `C(n, k)` enumerative coding)

## Requirements

### Requirement: Boolean Syllable Weight Scanner on the Layer 0 Bus
Given a stream of 10-bit *Māheśvara* phoneme words (`base[5:0], len[1:0], nasal, padanta`), a vowel (`base <= 8`) MUST be classified as **Guru (`1`)** iff any of the following pure-Boolean conditions holds:
1. `len == LEN_LONG` (or `base >= 5`, diphthongs `ए, ऐ, ओ, औ`), OR
2. Next phoneme is `BASE_ANUSVARA` (`43`) or `BASE_VISARGA` (`44`), OR
3. Next two phonemes are both consonants (`9 <= base <= 42`, conjunct *saṁyoga*).

Otherwise, the vowel MUST be classified as **Laghu (`0`)**.

#### Scenario: Śuklāmbaradharaṁ accurate scan
- **GIVEN** `शुक्लाम्बरधरं` encoded on the Layer 0 bus
- **WHEN** scanned by the Boolean Syllable Weight Scanner
- **THEN** the output MUST be `110001` (`śu`=1 before `kl`, `klām`=1, `ba`=0, `ra`=0, `dha`=0, `raṁ`=1).

### Requirement: Bijective Naṣṭa / Uddiṣṭa Codec
For all bit lengths `n >= 1` and all 1-based indices `idx in [1, 2^n]`:
- `uddista(nasta(idx, n)) == idx`
- `nasta(uddista(bits), n) == bits`

### Requirement: Bijective Meru Prastāra Enumerative Compression
For any `n`-bit binary sequence with `k` ones:
- `meru_rank(bits)` MUST return an integer in `[0, C(n, k) - 1]`.
- `meru_unrank(rank, n, k)` MUST exactly recover `bits`.
- Storage cost is `ceil(log2(C(n, k)))` bits (strictly `<= n` bits).

### Requirement: Lossless Layer 0 Sanskrit Bit-Packing Compression
A Devanagari verse MUST round-trip losslessly through the Layer 0 packed binary representation (`encode_compressed -> decode_compressed == original`) and report exact byte/bit savings vs. UTF-8 and vs. `zlib`.

### Requirement: Synthesizable Verilog Hardware Core
MUST emit `hw/pingala_prosody_core.v` (combinational 3-phoneme window Guru/Laghu detector + 3-bit *gaṇa* slicer) and `hw/tb_pingala_prosody_core.v`.

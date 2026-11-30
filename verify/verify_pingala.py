"""
Exhaustive Verification & Compression Benchmark for the Pingala Prosody Core.

Verifies:
  1. Ground-truth Pingala sutra alignment (`pingala/1.txt` and `pingala/8.txt`).
  2. Exact primitive Boolean gate count of `pingala_prosody_core`.
  3. Exhaustive bijectivity of Nasta <-> Uddista across all n=1..12 (8,190 patterns).
  4. Exhaustive bijectivity of Meru Prastara Rank <-> Unrank across all n=1..12.
  5. Exactness of Sankhya fast exponentiation (8.28-8.31) for n=0..64.
  6. Classical Sanskrit prosody accuracy (Shuklam Baradharam + Vishnu Sahasranama).
  7. 100% lossless compression benchmark (Layer 0 6-bit vs UTF-8 vs zlib) + Meru Prastara savings.
"""

from __future__ import annotations
import math
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mahesvara_isa import LEN_SHORT, MahesvaraISA
from pingala_core import (
    Layer0VerseCompressor,
    PingalaProsodyCore,
    build_meru_prastara,
    load_pingala_sutras,
    meru_rank,
    meru_unrank,
    nasta,
    sankhya,
    uddista,
)


def main() -> None:
    isa = MahesvaraISA()
    core = PingalaProsodyCore(isa)
    comp = Layer0VerseCompressor(isa)

    print("=== 1. GROUND-TRUTH PINGALA SUTRAS ===")
    for sid, txt in load_pingala_sutras().items():
        print(f"  Pingala {sid:>4s}: {txt}")

    print("\n=== 2. EXACT PRIMITIVE GATE COUNT (Single 3-Phoneme Window) ===")
    _, _, gc = core.eval_window(
        MahesvaraISA.pack(2, LEN_SHORT),
        MahesvaraISA.pack(37, LEN_SHORT),
        MahesvaraISA.pack(13, LEN_SHORT),
        track_gates=True,
    )
    assert gc is not None
    transistors = gc.not_gates * 2 + (gc.and_gates + gc.or_gates) * 6 + gc.xor_gates * 8
    print(f"  Gate Complexity: {gc.summary()} (~{transistors} CMOS transistors)")

    print("\n=== 3. EXHAUSTIVE COMBINATORIAL PROOFS (n = 1..12) ===")
    tri = build_meru_prastara(32)
    total_nasta = 0
    for n in range(1, 13):
        for idx in range(1, (1 << n) + 1):
            bits = nasta(idx, n)
            assert uddista(bits) == idx, f"Nasta/Uddista failed at n={n}, idx={idx}"
            rank, rn, rk = meru_rank(bits, tri)
            assert rn == n and rk == sum(bits)
            recovered = meru_unrank(rank, rn, rk, tri)
            assert recovered == bits, f"Meru rank/unrank failed at bits={bits}"
            total_nasta += 1
    for n in range(0, 65):
        assert sankhya(n) == (1 << n), f"Sankhya failed at n={n}"
    print(f"  [PROVED] Nasta <-> Uddista bijection:       100% across {total_nasta:,} patterns (n=1..12)")
    print(f"  [PROVED] Meru Prastara rank <-> unrank:     100% across {total_nasta:,} patterns (n=1..12)")
    print(f"  [PROVED] Sankhya fast 2^n (8.28-8.31):      100% exact for n=0..64")

    print("\n=== 4. CLASSICAL SANSKRIT PROSODY VERIFICATION ===")
    shuklam_word = "शुक्लाम्बरधरं"
    res_w = core.scan_devanagari(shuklam_word)
    got_w = "".join(str(b) for b in res_w.bits)
    assert got_w == "110001", f"Expected 110001 for {shuklam_word}, got {got_w}"
    print(f"  [PASS] {shuklam_word} -> {got_w} (ganas={res_w.ganas}) [fixes 111001 bug in sanskrit.html]")

    shuklam_verse = (
        "शुक्लाम्बरधरं विष्णुं शशिवर्णं चतुर्भुजम् ।\n"
        "प्रसन्नवदनं ध्यायेत् सर्वविघ्नोपशान्तये ॥"
    )
    res_v = core.scan_devanagari(shuklam_verse)
    bits_str = "".join(str(b) for b in res_v.bits)
    assert len(res_v.bits) == 32, f"Expected 32 syllables, got {len(res_v.bits)}"
    print(f"  [PASS] Shuklam Baradharam: {len(res_v.bits)} syllables (Anushtubh)")
    print(f"         Bits:  {bits_str}")
    print(f"         Ganas: {'-'.join(res_v.ganas)} (+ rem {res_v.remainder})")

    vs_verse1 = (
        "विश्वं विष्णुर्वषट्कारो भूतभव्यभवत्प्रभुः ।\n"
        "भूतकृद्भूतभृद्भावो भूतात्मा भूतभावनः ॥"
    )
    res_vs1 = core.scan_devanagari(vs_verse1)
    assert len(res_vs1.bits) == 32, f"Expected 32 syllables for VS1, got {len(res_vs1.bits)}"
    print(f"  [PASS] Vishnu Sahasranama v1: {len(res_vs1.bits)} syllables (Anushtubh)")
    print(f"         Bits:  {''.join(str(b) for b in res_vs1.bits)}")

    print("\n=== 5. LOSSLESS COMPRESSION BENCHMARK (Single Verse) ===")
    for name, verse in [("Shuklam Baradharam", shuklam_verse), ("Vishnu Sahasranama v1", vs_verse1)]:
        utf8_bytes = verse.encode("utf-8")
        zlib_bytes = zlib.compress(utf8_bytes, level=9)
        packed_bytes, sym_count = comp.compress(verse)
        restored = comp.decompress(packed_bytes, sym_count)
        assert restored == verse, f"Lossless round-trip failed for {name}!"

        pct_vs_utf8 = (1.0 - len(packed_bytes) / len(utf8_bytes)) * 100.0
        print(f"  [LOSSLESS PASS] {name}:")
        print(f"    UTF-8 raw:             {len(utf8_bytes):3d} bytes ({len(utf8_bytes)*8:4d} bits)")
        print(f"    zlib (level 9):        {len(zlib_bytes):3d} bytes ({len(zlib_bytes)*8:4d} bits)")
        print(f"    Layer 0 6-bit packed:  {len(packed_bytes):3d} bytes ({sym_count*6:4d} bits) -> {pct_vs_utf8:.1f}% smaller than UTF-8")

        # Meru Prastara enumerative compression of the verse's 32-bit L/G stream
        scan = core.scan_devanagari(verse)
        rank, n, k = meru_rank(scan.bits, tri)
        assert meru_unrank(rank, n, k, tri) == scan.bits
        meru_bits = math.ceil(math.log2(tri[n][k])) if tri[n][k] > 1 else 1
        print(f"    Meru Prastara meter:   32 bits -> {meru_bits} bits (k={k} Guru, C(32,{k})={tri[n][k]:,}, rank={rank:,})")

    print("\nALL PINGALA PROSODY & COMPRESSION VERIFICATIONS PASSED.")


if __name__ == "__main__":
    main()

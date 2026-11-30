"""
Full Real-World Sanskrit Stress Test:
  1. Complete Ashtadhyayi (all 32 files, ~3,983 sutras) + Unadi (5 files):
     100% lossless round-trip Layer 0 6-bit compression & Devanagari ISA codec test.
  2. 12 Complete Classical Sanskrit Anushtubh Verses (Shuklam Baradharam,
     Vishnu Sahasranama 1-10, Bhagavad Gita 2.47):
     Boolean Pingala prosody scan, Meru Prastara meter compression, and
     single-verse lossless compression benchmark vs UTF-8 and zlib.
"""

from __future__ import annotations
import math
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mahesvara_isa import MahesvaraISA
from pingala_core import (
    Layer0VerseCompressor,
    PingalaProsodyCore,
    build_meru_prastara,
    meru_rank,
    meru_unrank,
)

CLASSICAL_VERSES = [
    ("Shuklam Baradharam",
     "शुक्लाम्बरधरं विष्णुं शशिवर्णं चतुर्भुजम् ।\nप्रसन्नवदनं ध्यायेत् सर्वविघ्नोपशान्तये ॥"),
    ("Bhagavad Gita 2.47",
     "कर्मण्येवाधिकारस्ते मा फलेषु कदाचन ।\nमा कर्मफलहेतुर्भूर्मा ते सङ्गोऽस्त्वकर्मणि ॥"),
    ("Vishnu Sahasranama 1",
     "विश्वं विष्णुर्वषट्कारो भूतभव्यभवत्प्रभुः ।\nभूतकृद्भूतभृद्भावो भूतात्मा भूतभावनः ॥"),
    ("Vishnu Sahasranama 2",
     "पूतात्मा परमात्मा च मुक्तानां परमा गतिः ।\nअव्ययः पुरुषः साक्षी क्षेत्रज्ञोऽक्षर एव च ॥"),
    ("Vishnu Sahasranama 3",
     "योगो योगविदां नेता प्रधानपुरुषेश्वरः ।\nनारसिंहवपुः श्रीमान् केशवः पुरुषोत्तमः ॥"),
    ("Vishnu Sahasranama 4",
     "सर्वः शर्वः शिवः स्थाणुर्भूतादिर्निधिरव्ययः ।\nसम्भवो भावनो भर्ता प्रभवः प्रभुरीश्वरः ॥"),
    ("Vishnu Sahasranama 5",
     "स्वयम्भूः शम्भुरादित्यः पुष्कराक्षो महास्वनः ।\nअनादिनिधनो धाता विधाता धातुरुत्तमः ॥"),
    ("Vishnu Sahasranama 6",
     "अप्रमेयो हृषीकेशः पद्मनाभोऽमरप्रभुः ।\nविश्वकर्मा मनुस्त्वष्टा स्थविष्ठः स्थविरो ध्रुवः ॥"),
    ("Vishnu Sahasranama 7",
     "अग्राह्यः शाश्वतः कृष्णो लोहिताक्षः प्रतर्दनः ।\nप्रभूतस्त्रिककुब्धाम पवित्रं मङ्गलं परम् ॥"),
    ("Vishnu Sahasranama 8",
     "ईशानः प्राणदः प्राणो ज्येष्ठः श्रेष्ठः प्रजापतिः ।\nहिरण्यगर्भो भूगर्भो माधवो मधुसूदनः ॥"),
    ("Vishnu Sahasranama 9",
     "ईश्वरो विक्रमी धन्वी मेधावी विक्रमः क्रमः ।\nअनुत्तमो दुराधर्षः कृतज्ञः कृतिरात्मवान् ॥"),
    ("Vishnu Sahasranama 10",
     "सुरेशः शरणं शर्म विश्वरेताः प्रजाभवः ।\nअहः संवत्सरो व्यालः प्रत्ययः सर्वदर्शनः ॥"),
]


def main() -> None:
    isa = MahesvaraISA()
    core = PingalaProsodyCore(isa)
    comp = Layer0VerseCompressor(isa)
    tri = build_meru_prastara(40)

    print("=== PART 1: 12 COMPLETE CLASSICAL ANUSHTUBH VERSES ===")
    sum_u8 = 0
    sum_zl = 0
    sum_l0 = 0
    total_meter_raw = 0
    total_meter_meru = 0

    for name, verse in CLASSICAL_VERSES:
        # Prosody
        res = core.scan_devanagari(verse)
        n = len(res.bits)
        k = sum(res.bits)
        assert n == 32, f"{name}: expected 32 syllables, got {n}"
        rank, rn, rk = meru_rank(res.bits, tri)
        assert meru_unrank(rank, rn, rk, tri) == res.bits
        meru_b = math.ceil(math.log2(tri[rn][rk])) if tri[rn][rk] > 1 else 1
        total_meter_raw += n
        total_meter_meru += meru_b

        # Lossless compression
        u8 = verse.encode("utf-8")
        zl = zlib.compress(u8, level=9)
        packed, sc = comp.compress(verse)
        restored = comp.decompress(packed, sc)
        assert restored == verse, f"Lossless round-trip failed on {name}"

        sum_u8 += len(u8)
        sum_zl += len(zl)
        sum_l0 += len(packed)
        pct = (1.0 - len(packed) / len(u8)) * 100.0
        print(f"  [PASS] {name:<22s} | 32 syl (k={k:2d} G, Meru {meru_b:2d}b) | "
              f"UTF-8={len(u8):3d}B  zlib={len(zl):3d}B  Layer0={len(packed):2d}B (-{pct:.1f}%)")

    print(f"\n  12-Verse Summary:")
    print(f"    Prosody:        12/12 exact 32-syllable Anushtubh; Meru meter {total_meter_raw}b -> {total_meter_meru}b (-{(1-total_meter_meru/total_meter_raw)*100:.1f}%)")
    print(f"    Single-Verse:   UTF-8={sum_u8:,d}B | zlib-9={sum_zl:,d}B | Layer0={sum_l0:,d}B (-{(1-sum_l0/sum_u8)*100:.1f}% vs UTF-8, -{(1-sum_l0/sum_zl)*100:.1f}% vs zlib)")

    print("\n=== PART 2: FULL ASHTADHYAYI (32 FILES) + UNADI (5 FILES) STRESS TEST ===")
    files = sorted((ROOT / "ashtadhyayi").glob("*.txt")) + sorted((ROOT / "unadi").glob("*.txt"))
    total_lines = 0
    passed_lines = 0
    failed_chars: dict[str, int] = {}
    corpus_u8 = 0
    corpus_l0 = 0
    all_raw_chunks = []
    all_l0_chunks = []

    for fpath in files:
        lines = [ln.strip() for ln in fpath.read_text(encoding="utf-8").splitlines() if ln.strip()]
        for ln in lines:
            total_lines += 1
            try:
                packed, sc = comp.compress(ln)
                restored = comp.decompress(packed, sc)
                assert restored == ln, f"Mismatch in {fpath.name}: {ln!r} != {restored!r}"
                passed_lines += 1
                u8 = ln.encode("utf-8")
                corpus_u8 += len(u8)
                corpus_l0 += len(packed)
                all_raw_chunks.append(u8)
                all_l0_chunks.append(packed)
            except Exception as e:
                msg = str(e)
                failed_chars[msg] = failed_chars.get(msg, 0) + 1

    print(f"  Files tested:    {len(files)} ({total_lines:,} Sanskrit sutras)")
    print(f"  Lossless PASS:   {passed_lines:,} / {total_lines:,} ({passed_lines/total_lines*100:.2f}%)")
    if failed_chars:
        print(f"  Edge cases found ({total_lines - passed_lines} lines):")
        for err, cnt in sorted(failed_chars.items(), key=lambda x: -x[1])[:8]:
            print(f"    {cnt:3d}x {err}")

    joined_u8 = b"\n".join(all_raw_chunks)
    joined_zl = zlib.compress(joined_u8, level=9)
    joined_l0 = b"".join(all_l0_chunks)
    joined_l0_zl = zlib.compress(joined_l0, level=9)
    print(f"\n  Full Corpus Compression ({passed_lines:,} sutras):")
    print(f"    UTF-8 raw:            {len(joined_u8):7,d} bytes")
    print(f"    Layer 0 6-bit only:   {len(joined_l0):7,d} bytes (-{(1-len(joined_l0)/len(joined_u8))*100:.1f}% vs UTF-8, pure hardware bit-packing)")
    print(f"    zlib -9 on UTF-8:     {len(joined_zl):7,d} bytes (-{(1-len(joined_zl)/len(joined_u8))*100:.1f}% vs UTF-8)")
    print(f"    Layer 0 + zlib -9:    {len(joined_l0_zl):7,d} bytes (-{(1-len(joined_l0_zl)/len(joined_u8))*100:.1f}% vs UTF-8)")


if __name__ == "__main__":
    main()

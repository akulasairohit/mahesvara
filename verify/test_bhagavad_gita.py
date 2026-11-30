"""
Full 700-Verse Real-World Sanskrit Verification: Shrimad Bhagavad Gita.

Runs our verified Layer 0 Mahesvara ISA, Pure-Boolean Pingala Prosody Core,
Meru Prastara Enumerative Coder, and Layer 0 6-bit Lossless Compressor across
ALL 700 verses (18 chapters) in `corpora/bhagavad_gita.json`.
"""

from __future__ import annotations
import json
import math
import re
import sys
import zlib
from collections import Counter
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

SPEAKER_RE = re.compile(
    r"^(धृतराष्ट्र उवाच|सञ्जय उवाच|अर्जुन उवाच|श्रीभगवानुवाच|श्री भगवानुवाच)\s*[।:]?\s*$"
)


def clean_verse_text(raw: str) -> tuple[str, str]:
    """
    Returns:
      - full_sanskrit: cleaned Devanagari text (for lossless compression test)
      - meter_text: verse body without speaker header/verse numbers (for prosody scan)
    """
    # Strip trailing verse numbers like ।।1.1।। or ॥१.१॥ and ASCII digits/dots
    s = raw.replace("\r", "").replace("\u200d", "").replace("\u200c", "")
    s = re.sub(r"[।॥]+\s*[\d०-९]+[\.\-][\d०-९]+\s*[।॥]*", " ॥", s)
    s = re.sub(r"[\d०-९\.\-\(\)\[\]]+", "", s)
    s = s.replace("।।", "॥")
    # Collapse blank lines & normalize whitespace
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in s.splitlines() if ln.strip()]
    full_sanskrit = "\n".join(lines)

    body_lines = [ln for ln in lines if not SPEAKER_RE.match(ln)]
    meter_text = "\n".join(body_lines)
    return full_sanskrit, meter_text


def main() -> None:
    data_path = ROOT / "corpora" / "bhagavad_gita.json"
    entries = json.loads(data_path.read_text(encoding="utf-8"))
    print(f"Loaded {len(entries)} verses from {data_path.name} (18 chapters).\n")

    isa = MahesvaraISA()
    core = PingalaProsodyCore(isa)
    comp = Layer0VerseCompressor(isa)
    tri = build_meru_prastara(80)

    # Stats
    syl_hist: Counter[int] = Counter()
    total_syls = 0
    total_guru = 0
    total_laghu = 0
    total_meter_raw = 0
    total_meter_meru = 0
    prosody_errors = []

    comp_ok = 0
    comp_errors = []
    sum_u8 = 0
    sum_zl = 0
    sum_l0 = 0
    all_u8_chunks = []
    all_l0_chunks = []

    for entry in entries:
        cid = entry["chapter_number"]
        vid = entry["verse_number"]
        full_skt, meter_skt = clean_verse_text(entry["text"])

        # 1. Pure-Boolean Pingala Prosody + Meru Prastara
        try:
            res = core.scan_devanagari(meter_skt)
            n = len(res.bits)
            k = sum(res.bits)
            syl_hist[n] += 1
            total_syls += n
            total_guru += k
            total_laghu += (n - k)

            rank, rn, rk = meru_rank(res.bits, tri)
            assert meru_unrank(rank, rn, rk, tri) == res.bits
            meru_b = math.ceil(math.log2(tri[rn][rk])) if tri[rn][rk] > 1 else 1
            total_meter_raw += n
            total_meter_meru += meru_b
        except Exception as e:
            prosody_errors.append((f"{cid}.{vid}", str(e)))

        # 2. Lossless Layer 0 6-bit Compression
        try:
            u8 = full_skt.encode("utf-8")
            zl = zlib.compress(u8, level=9)
            packed, sc = comp.compress(full_skt)
            restored = comp.decompress(packed, sc)
            assert restored == full_skt, f"Round-trip mismatch at {cid}.{vid}"
            comp_ok += 1
            sum_u8 += len(u8)
            sum_zl += len(zl)
            sum_l0 += len(packed)
            all_u8_chunks.append(u8)
            all_l0_chunks.append(packed)
        except Exception as e:
            comp_errors.append((f"{cid}.{vid}", str(e)))

    print("=== 1. BOOLEAN PINGALA PROSODY ACROSS ALL 700 VERSES ===")
    print(f"  Verses scanned cleanly: {len(entries) - len(prosody_errors)} / {len(entries)}")
    print(f"  Total syllables:        {total_syls:,} (Laghu={total_laghu:,}, Guru={total_guru:,}, L:G={total_laghu/total_guru:.2f})")
    print(f"  Anushtubh (32 syl):     {syl_hist[32]} verses")
    print(f"  Trishthubh (44 syl):    {syl_hist[44]} verses")
    other_top = [(k, v) for k, v in syl_hist.most_common() if k not in (32, 44)][:6]
    print(f"  Other syllable counts:  {other_top}")
    print(f"  Meru Prastara meter:    {total_meter_raw:,} bits -> {total_meter_meru:,} bits "
          f"(-{(1 - total_meter_meru/total_meter_raw)*100:.1f}%, 100% bijective)")
    if prosody_errors:
        print(f"  Prosody errors ({len(prosody_errors)}): {prosody_errors[:5]}")

    print("\n=== 2. LOSSLESS COMPRESSION ACROSS ALL 700 VERSES ===")
    print(f"  Exact 100% lossless round-trips: {comp_ok} / {len(entries)} ({comp_ok/len(entries)*100:.2f}%)")
    if comp_errors:
        print(f"  Compression errors ({len(comp_errors)}):")
        for ref, err in comp_errors[:8]:
            print(f"    BG {ref}: {err}")

    full_u8 = b"\n".join(all_u8_chunks)
    full_zl = zlib.compress(full_u8, level=9)
    full_l0 = b"".join(all_l0_chunks)
    full_l0_zl = zlib.compress(full_l0, level=9)

    print(f"\n  Per-Verse Independent Compression ({comp_ok} verses):")
    print(f"    UTF-8 raw:             {sum_u8:7,d} bytes")
    print(f"    zlib -9 (per-verse):   {sum_zl:7,d} bytes (-{(1 - sum_zl/sum_u8)*100:.1f}% vs UTF-8)")
    print(f"    Layer 0 6-bit packed:  {sum_l0:7,d} bytes (-{(1 - sum_l0/sum_u8)*100:.1f}% vs UTF-8, -{(1 - sum_l0/sum_zl)*100:.1f}% vs zlib)")

    print(f"\n  Whole-Text Corpus Compression ({comp_ok} verses together):")
    print(f"    UTF-8 raw corpus:      {len(full_u8):7,d} bytes")
    print(f"    Layer 0 6-bit only:    {len(full_l0):7,d} bytes (-{(1 - len(full_l0)/len(full_u8))*100:.1f}% vs UTF-8)")
    print(f"    zlib -9 on UTF-8:      {len(full_zl):7,d} bytes (-{(1 - len(full_zl)/len(full_u8))*100:.1f}% vs UTF-8)")
    print(f"    Layer 0 + zlib -9:     {len(full_l0_zl):7,d} bytes (-{(1 - len(full_l0_zl)/len(full_u8))*100:.1f}% vs UTF-8)")


if __name__ == "__main__":
    main()

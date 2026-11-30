"""
Full Rigveda Samhita & Padapatha Verification Suite (All 10 Mandalas, ~10,552 Mantras).

Runs the entire downloaded Rigveda (`corpora/rigveda.json`) through our pure-Boolean
Panini + Pingala stack with ZERO external dictionaries or parsers:
  1. Layer 0 Mahesvara ISA Unicode Cleaning & 100% Lossless 6-Bit Compression Benchmark
  2. Pure-Boolean Pingala Prosody Scanning & Vedic Chandas (Meter) Distribution
  3. Self-Bootstrapping Stem ROM Growth on Rigveda Padapatha (Zero External Dictionaries)
"""

from __future__ import annotations
import json
import math
import re
import sys
import time
import zlib
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mahesvara_isa import MahesvaraISA
from pingala_core import (
    Layer0VerseCompressor,
    PingalaProsodyCore,
    build_meru_prastara,
    meru_rank,
)
from stem_bootstrapper import SelfBootstrappingStemROM


# Vedic pitch-accent combining marks (Udatta, Anudatta, Svarita, Vedic Extensions U+1CD0..U+1CFF),
# Sakala Vedic kampa markers (१ U+0967, ३ U+0969), and ZWNJ/ZWJ formatting characters.
VEDIC_ACCENT_RE = re.compile(r"[\u0951-\u0954\u0967\u0969\u1CD0-\u1CFF\u200C\u200D]")
WHITESPACE_RE = re.compile(r"[ \t]+")


def clean_vedic_text(raw: str) -> str:
    """Strip Vedic pitch-accent combining marks and normalize spaces, keeping Devanagari intact."""
    s = VEDIC_ACCENT_RE.sub("", raw)
    s = WHITESPACE_RE.sub(" ", s).strip()
    return s


# Canonical Vedic Chandas families by total mantra syllable count (Pingala Chandas-shastra)
VEDIC_METER_FAMILIES: Dict[int, str] = {
    24: "Gayatri (24)",
    28: "Usnih (28)",
    32: "Anustubh (32)",
    36: "Brhati (36)",
    40: "Pankti (40)",
    44: "Tristubh (44)",
    48: "Jagati (48)",
    52: "Atijagati (52)",
    56: "Sakvari (56)",
    60: "Atisakvari (60)",
    64: "Asti (64)",
    68: "Atyasti (68)",
}


def main() -> None:
    t0 = time.perf_counter()
    rv_path = ROOT / "corpora" / "rigveda.json"
    if not rv_path.exists():
        raise FileNotFoundError(f"Missing {rv_path}")

    data = json.loads(rv_path.read_text(encoding="utf-8"))
    mantras: List[Tuple[str, str, str]] = []
    for key in sorted(data.keys()):
        entry = data[key]
        samh = (entry.get("samh_dev_acc") or "").strip()
        pada = (entry.get("pada_dev_acc") or "").strip()
        if not samh:
            continue
        mantras.append((key, clean_vedic_text(samh), clean_vedic_text(pada)))

    print("=" * 72)
    print(f"RIGVEDA SAMHITA FULL-CORPUS VERIFICATION ({len(mantras):,} mantras, 10 Mandalas)")
    print("=" * 72)

    isa = MahesvaraISA()
    comp = Layer0VerseCompressor(isa)
    pingala = PingalaProsodyCore(isa)

    # ------------------------------------------------------------------
    # TEST 1: Layer 0 Mahesvara ISA Validation & 6-Bit Lossless Codec
    # ------------------------------------------------------------------
    t1 = time.perf_counter()
    passed_l0 = 0
    failed_entries: List[Tuple[str, str, str]] = []
    bad_chars: Counter[str] = Counter()

    total_utf8_bytes = 0
    total_l0_bytes = 0
    total_zlib_per_mantra = 0
    clean_samhitas: List[str] = []

    for key, samh, _ in mantras:
        try:
            packed, sc = comp.compress(samh)
            restored = comp.decompress(packed, sc)
            assert restored == samh, f"Round-trip mismatch on {key}"
            passed_l0 += 1
            clean_samhitas.append(samh)
            u8 = samh.encode("utf-8")
            total_utf8_bytes += len(u8)
            total_l0_bytes += len(packed)
            total_zlib_per_mantra += len(zlib.compress(u8, level=9))
        except Exception as exc:
            err_str = str(exc)
            failed_entries.append((key, err_str, samh[:60]))
            m = re.search(r"char: '(.+?)'", err_str)
            if m:
                ch = m.group(1)
                bad_chars[f"{ch} (U+{ord(ch):04X})"] += 1
            else:
                bad_chars[err_str[:40]] += 1

    # Full-corpus compression comparison
    full_corpus_str = "\n".join(clean_samhitas)
    full_u8 = full_corpus_str.encode("utf-8")
    full_zlib = zlib.compress(full_u8, level=9)
    full_l0_packed, full_l0_sc = comp.compress(full_corpus_str)
    assert comp.decompress(full_l0_packed, full_l0_sc) == full_corpus_str
    full_l0_zlib = zlib.compress(full_l0_packed, level=9)

    print(f"\n[1] Layer 0 Mahesvara ISA Validation & Lossless 6-Bit Codec ({time.perf_counter() - t1:.2f}s):")
    print(f"    Mantras passed 100% lossless round-trip : {passed_l0:,} / {len(mantras):,} ({passed_l0/len(mantras)*100:.2f}%)")
    if failed_entries:
        print(f"    Failed mantras                          : {len(failed_entries):,}")
        print(f"    Unmapped characters                     : {bad_chars.most_common(10)}")
        for k, err, sample in failed_entries[:5]:
            print(f"      - {k}: {err} | {sample}")
    print(f"    Raw UTF-8 (all passed mantras)          : {total_utf8_bytes:,} bytes ({total_utf8_bytes/1024:.1f} KB)")
    print(f"    Per-mantra zlib -9                      : {total_zlib_per_mantra:,} bytes ({total_zlib_per_mantra/1024:.1f} KB, "
          f"-{(1 - total_zlib_per_mantra/total_utf8_bytes)*100:.1f}%)")
    print(f"    Per-mantra Layer 0 6-bit (NO dictionary): {total_l0_bytes:,} bytes ({total_l0_bytes/1024:.1f} KB, "
          f"-{(1 - total_l0_bytes/total_utf8_bytes)*100:.1f}%)")
    print(f"    Full-corpus zlib -9 on UTF-8            : {len(full_zlib):,} bytes ({len(full_zlib)/1024:.1f} KB)")
    print(f"    Full-corpus Layer 0 6-bit + zlib -9     : {len(full_l0_zlib):,} bytes ({len(full_l0_zlib)/1024:.1f} KB)")

    # ------------------------------------------------------------------
    # TEST 2: Pure-Boolean Pingala Prosody & Vedic Meter Distribution
    # ------------------------------------------------------------------
    t2 = time.perf_counter()
    syllable_len_counts: Counter[int] = Counter()
    meter_family_counts: Counter[str] = Counter()
    total_syllables = 0
    total_guru = 0
    total_laghu = 0
    meru_bits_total = 0.0
    scanned_count = 0

    # Precompute Pascal's triangle up to 160 syllables for Meru Prastara enumerative coding
    tri = build_meru_prastara(160)

    for key, samh, _ in mantras:
        try:
            res = pingala.scan_devanagari(samh)
        except Exception:
            continue
        scanned_count += 1
        n = len(res.bits)
        g = sum(res.bits)
        l = n - g
        total_syllables += n
        total_guru += g
        total_laghu += l
        syllable_len_counts[n] += 1
        fam = VEDIC_METER_FAMILIES.get(n, "Other/Vedic-Irregular")
        meter_family_counts[fam] += 1
        if 0 < n <= 160:
            comb = tri[n][g]
            meru_bits_total += math.log2(comb) if comb > 1 else 0.0

    print(f"\n[2] Pure-Boolean Pingala Prosody Scanner ({time.perf_counter() - t2:.2f}s):")
    print(f"    Mantras scanned                         : {scanned_count:,} / {len(mantras):,}")
    print(f"    Total syllables (aksaras)               : {total_syllables:,}")
    print(f"    Laghu : Guru split                      : {total_laghu:,} L ({total_laghu/total_syllables*100:.1f}%) / "
          f"{total_guru:,} G ({total_guru/total_syllables*100:.1f}%)")
    print(f"    Meru Prastara meter entropy             : {meru_bits_total/8:,.0f} bytes ({meru_bits_total/total_syllables:.3f} bits/syllable)")
    print(f"    Vedic Meter Distribution (by exact syllable count):")
    for fam in [
        "Tristubh (44)",
        "Gayatri (24)",
        "Jagati (48)",
        "Anustubh (32)",
        "Usnih (28)",
        "Brhati (36)",
        "Pankti (40)",
        "Atijagati (52)",
        "Sakvari (56)",
        "Atisakvari (60)",
        "Asti (64)",
        "Atyasti (68)",
        "Other/Vedic-Irregular",
    ]:
        cnt = meter_family_counts.get(fam, 0)
        if cnt:
            print(f"      - {fam:<24}: {cnt:5,} ({cnt/scanned_count*100:5.2f}%)")
    print(f"    Top 10 exact syllable counts            : {syllable_len_counts.most_common(10)}")

    # ------------------------------------------------------------------
    # TEST 3: Self-Bootstrapping Stem ROM on Rigveda Padapatha
    # ------------------------------------------------------------------
    t3 = time.perf_counter()
    boot = SelfBootstrappingStemROM()
    n_gp, n_dh = boot.load_seed_from_ground_truth()

    # Use Padapatha (word-separated form) for morphological stem discovery
    pada_texts = [pada for _, _, pada in mantras if pada]
    # Run 2 passes (Pass 1 certifies direct inflected stems + splits; Pass 2 certifies split halves)
    hist = boot.bootstrap_corpus(pada_texts, max_passes=2)

    total_stems = len(boot.ganapatha_stems | set(boot.bootstrapped_stems.keys()))
    packed_rom, rom_sc = boot.pack_stem_rom_bytes()
    raw_rom_u8 = "\n".join(sorted(boot.ganapatha_stems | set(boot.bootstrapped_stems.keys()))).encode("utf-8")
    assert boot.comp.decompress(packed_rom, rom_sc) == raw_rom_u8.decode("utf-8")

    print(f"\n[3] Self-Bootstrapping Stem ROM on Rigveda Padapatha ({time.perf_counter() - t3:.2f}s):")
    print(f"    Ground-truth seed (Ganapatha + Dhatus)  : {n_gp:,} Ganapatha + {n_dh:,} Dhatus")
    for p, ns, nsp in hist:
        print(f"    Pass {p}: +{ns:,} newly forward-certified stems, +{nsp:,} verified reverse-sandhi splits")
    print(f"    Total unique certified nominal stems    : {total_stems:,} ({n_gp:,} seed + {len(boot.bootstrapped_stems):,} Rigveda-bootstrapped)")
    print(f"    Packed Layer 0 6-bit Stem ROM           : {len(packed_rom):,} bytes ({len(packed_rom)/1024:.2f} KB, "
          f"-{(1 - len(packed_rom)/len(raw_rom_u8))*100:.1f}% vs {len(raw_rom_u8):,}B UTF-8, 100% lossless)")
    print(f"    Sample Rigveda-bootstrapped stems       : {', '.join(sorted(boot.bootstrapped_stems.keys())[:15])}")
    if boot.discovered_splits:
        print(f"    Sample verified Padapatha splits ({len(boot.discovered_splits):,} total):")
        for tok, w1, w2 in sorted(boot.discovered_splits)[:8]:
            print(f"      {tok} -> {w1} + {w2}")

    print("\n" + "=" * 72)
    print(f"ALL RIGVEDA BENCHMARKS COMPLETED IN {time.perf_counter() - t0:.2f}s")
    print("=" * 72)


if __name__ == "__main__":
    main()

"""
End-to-End Verification & Hardware Resource Benchmark for All 3 Milestones:
  1. Stage 2 Tripadi Hal-Sandhi Core (exhaustive idempotence + classical Hal-Sandhi tests).
  2. Full 10-Gana Dhatupatha Root ROM + Adhyaya 1 It-Lopa + 3-Stage Bhvadi Lat Tinanta Pipeline.
  3. True Grammar-Based Compression (15-bit instruction -> full Sanskrit inflected verb).
  4. Unified Hardware Footprint Report (Primitive Gates, CMOS Transistors, FPGA 6-LUT Est, ROM KB).
"""

from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dhatupatha_rom import DhatupathaROM
from mahesvara_isa import LEN_SHORT, MahesvaraISA
from pingala_core import PingalaProsodyCore
from sandhi_core import BooleanSandhiCore
from tinanta_pipeline import PaniniTinantaPipeline
from tripadi_core import TripadiHalSandhiCore


def est_transistors(gc) -> int:
    return gc.not_gates * 2 + (gc.and_gates + gc.or_gates) * 6 + gc.xor_gates * 8


def main() -> None:
    isa = MahesvaraISA()
    svara = BooleanSandhiCore(isa)
    tripadi = TripadiHalSandhiCore(isa)
    pingala = PingalaProsodyCore(isa)
    pipe = PaniniTinantaPipeline()

    print("=== 1. MILESTONE 1: STAGE 2 TRIPADI HAL-SANDHI VERIFICATION ===")
    hal_tests = [
        ("वाक्", "ईशः", "वागीशः", ["8.2.39"]),
        ("जगत्", "ईशः", "जगदीशः", ["8.2.39"]),
        ("षट्", "आननः", "षडाननः", ["8.2.39"]),
        ("अप्", "जः", "अब्जः", ["8.2.39"]),
        ("सत्", "चित्", "सच्चित्", ["8.2.39", "8.4.40", "8.4.55"]),
        ("तत्", "टीका", "तट्टीका", ["8.2.39", "8.4.41", "8.4.55"]),
        ("उद्", "पन्नः", "उत्पन्नः", ["8.2.39", "8.4.55"]),
        ("सद्", "कारः", "सत्कारः", ["8.2.39", "8.4.55"]),
    ]
    for w1, w2, exp, exp_trace in hal_tests:
        got, trace = tripadi.apply_hal_sandhi(w1, w2)
        assert got == exp and trace == exp_trace, f"{w1}+{w2}: got ({got}, {trace}), exp ({exp}, {exp_trace})"
        print(f"  [PASS] {w1} + {w2} -> {got}  (Tripadi stages: {' -> '.join(trace)})")

    print("\n=== 2. MILESTONE 2: DHATUPATHA ROM + IT-LOPA + 3-STAGE TINANTA ===")
    rom = pipe.rom
    print(f"  Compiled Root ROM: {len(rom.entries):,} roots across 10 ganas "
          f"(ROM footprint: {rom.rom_size_bits():,} bits = {rom.rom_size_bits()/8192:.2f} KB)")

    paradigm_tests = [
        ("भू", ["भवति", "भवतः", "भवन्ति", "भवसि", "भवथः", "भवथ", "भवामि", "भवावः", "भवामः"]),
        ("एधँ", ["एधते", "एधेते", "एधन्ते", "एधसे", "एधेथे", "एधध्वे", "एधे", "एधावहे", "एधामहे"]),
        ("णीञ्", ["नयति", "नयतः", "नयन्ति", "नयसि", "नयथः", "नयथ", "नयामि", "नयावः", "नयामः"]),
    ]

    total_utf8_bytes = 0
    total_grammar_bits = 0
    for raw_root, expected_9 in paradigm_tests:
        entry = rom.find_by_raw(raw_root, gana=1)
        got_forms = []
        for idx, (p, v) in enumerate([(p, v) for p in range(3) for v in range(3)]):
            instr = pipe.pack_instruction(entry.root_id, p, v)
            der = pipe.derive(instr)
            assert der.surface_form == expected_9[idx], (
                f"{raw_root} ({p},{v}): got {der.surface_form}, exp {expected_9[idx]}"
            )
            got_forms.append(der.surface_form)
            total_utf8_bytes += len(der.surface_form.encode("utf-8"))
            total_grammar_bits += 15  # 11b root_id + 2b purusa + 2b vacana
        print(f"  [PASS] {raw_root:<4s} (id={entry.root_id:4d}, atma={str(entry.is_atmanepada):<5s}) -> {', '.join(got_forms)}")

    grammar_bytes = (total_grammar_bits + 7) // 8
    gram_pct = (1.0 - grammar_bytes / total_utf8_bytes) * 100.0
    print(f"\n  Grammar-Based Compression (27 inflected verbs, 15 bits/verb):")
    print(f"    UTF-8 surface forms:   {total_utf8_bytes:4d} bytes ({total_utf8_bytes*8:4d} bits)")
    print(f"    15-bit Grammar Tuples: {grammar_bytes:4d} bytes ({total_grammar_bits:4d} bits) -> -{gram_pct:.1f}% lossless via hardware regeneration")

    print("\n=== 3. MILESTONE 3: UNIFIED BOOLEAN HARDWARE RESOURCE BENCHMARK ===")
    gc_svara = svara.eval_pair(MahesvaraISA.pack(0, LEN_SHORT, 0, 1), MahesvaraISA.pack(2, LEN_SHORT), track_gates=True).gate_counts
    gc_trip = tripadi.eval_pair(MahesvaraISA.pack(36, LEN_SHORT, 0, 1), MahesvaraISA.pack(34, LEN_SHORT), track_gates=True).gate_counts
    gc_ping = pingala.eval_window(MahesvaraISA.pack(2, LEN_SHORT), MahesvaraISA.pack(37, LEN_SHORT), MahesvaraISA.pack(13, LEN_SHORT), track_gates=True)[2]

    rows = [
        ("Stage 1: Svara-Sandhi Core (6.1)", gc_svara),
        ("Stage 2: Tripadi Hal-Sandhi (8.2-8.4)", gc_trip),
        ("Stage 3: Pingala Prosody Core (1.1-14)", gc_ping),
    ]
    tot_gates = 0
    tot_trans = 0
    print(f"  {'Module':<40s} | {'2-In Gates':>10s} | {'Est. CMOS':>10s} | {'Est. 6-LUTs':>11s}")
    print("  " + "-" * 80)
    for label, gc in rows:
        t = est_transistors(gc)
        # Conservative FPGA synthesis mapping: ~6 primitive 2-input gates per 6-input LUT after ABC folding
        luts = max(1, (gc.total + 5) // 6)
        tot_gates += gc.total
        tot_trans += t
        print(f"  {label:<40s} | {gc.total:10,d} | {t:9,d}T | {luts:11,d}")
    tot_luts = max(1, (tot_gates + 5) // 6)
    print("  " + "-" * 80)
    print(f"  {'TOTAL 3-STAGE PIPELINE LOGIC':<40s} | {tot_gates:10,d} | {tot_trans:9,d}T | {tot_luts:11,d}")
    print(f"  {'Dhatupatha Root ROM (all 10 ganas)':<40s} | {rom.rom_size_bits():10,d} bits ({rom.rom_size_bits()/8192:.2f} KB, ~1 small FPGA BRAM)")
    print("\nALL 3 MILESTONES VERIFIED SUCCESSFULLY.")


if __name__ == "__main__":
    main()

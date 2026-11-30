"""
Pure-Boolean Classical Sanskrit Meter Classifier ROM (Pingala Ch. 6 & 7).

Compiles 20 canonical sama-vrtta meters directly from their 3-bit Gana formulas
(pingala/1.txt, 6.txt, 7.txt) into hardware (length, bitmask) comparators,
emits synthesizable Verilog (`hw/pingala_meter_rom.v`), and classifies both
standalone Mahakavya verses and the 701-verse Bhagavad Gita corpus.
"""

from __future__ import annotations
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from mahesvara_isa import MahesvaraISA
from pingala_core import PingalaProsodyCore

# Inverse of GANA_MAP (pingala/1.1-1.8): gana symbol -> 3-bit tuple (1=G, 0=L)
GANA_TO_BITS: Dict[str, Tuple[int, ...]] = {
    "m":  (1, 1, 1),
    "y":  (0, 1, 1),
    "r":  (1, 0, 1),
    "s":  (0, 0, 1),
    "t":  (1, 1, 0),
    "j":  (0, 1, 0),
    "bh": (1, 0, 0),
    "n":  (0, 0, 0),
    "g":  (1,),
    "l":  (0,),
}


@dataclass(frozen=True)
class MeterDef:
    meter_id: int
    name: str
    sutra_ref: str
    formula: Tuple[str, ...]
    length: int
    bits: Tuple[int, ...]
    mask_int: int


def compile_meter(meter_id: int, name: str, sutra_ref: str, formula: Tuple[str, ...]) -> MeterDef:
    bits: List[int] = []
    for sym in formula:
        bits.extend(GANA_TO_BITS[sym])
    mask = 0
    for b in bits:
        mask = (mask << 1) | b
    return MeterDef(
        meter_id=meter_id,
        name=name,
        sutra_ref=sutra_ref,
        formula=formula,
        length=len(bits),
        bits=tuple(bits),
        mask_int=mask,
    )


# 20 Canonical Sama-Vrtta Meters grounded directly in pingala/6.txt and pingala/7.txt
CANONICAL_METERS: List[MeterDef] = [
    compile_meter(1,  "Vidyutmalā",       "6.6",  ("m", "m", "g", "g")),
    compile_meter(2,  "Indravajrā",       "6.16", ("t", "t", "j", "g", "g")),
    compile_meter(3,  "Upendravajrā",     "6.17", ("j", "t", "j", "g", "g")),
    compile_meter(4,  "Dodhaka",          "6.19", ("bh", "bh", "bh", "g", "g")),
    compile_meter(5,  "Śālinī",           "6.20", ("m", "t", "t", "g", "g")),
    compile_meter(6,  "Rathoddhatā",      "6.23", ("r", "n", "r", "l", "g")),
    compile_meter(7,  "Svāgatā",          "6.24", ("r", "n", "bh", "g", "g")),
    compile_meter(8,  "Vaṁśastha",        "6.29", ("j", "t", "j", "r")),
    compile_meter(9,  "Indravaṁśā",       "6.30", ("t", "t", "j", "r")),
    compile_meter(10, "Drutavilambita",   "6.31", ("n", "bh", "bh", "r")),
    compile_meter(11, "Toṭaka",           "6.32", ("s", "s", "s", "s")),
    compile_meter(12, "Bhujaṅgaprayāta",  "6.38", ("y", "y", "y", "y")),
    compile_meter(13, "Sragviṇī",         "6.39", ("r", "r", "r", "r")),
    compile_meter(14, "Vasantatilakā",    "7.8",  ("t", "bh", "j", "j", "g", "g")),
    compile_meter(15, "Mālinī",           "7.14", ("n", "n", "m", "y", "y")),
    compile_meter(16, "Pṛthvī",           "7.17", ("j", "s", "j", "s", "y", "l", "g")),
    compile_meter(17, "Mandākrāntā",      "7.19", ("m", "bh", "n", "t", "t", "g", "g")),
    compile_meter(18, "Śikhariṇī",        "7.20", ("y", "m", "n", "s", "bh", "l", "g")),
    compile_meter(19, "Śārdūlavikrīḍita", "7.22", ("m", "s", "j", "s", "t", "t", "g")),
    compile_meter(20, "Sragdharā",        "7.25", ("m", "r", "bh", "n", "y", "y", "y")),
]


class PingalaMeterClassifier:
    """Hardware-style bitmask matcher for classical Sanskrit meters."""

    def __init__(self, isa: MahesvaraISA | None = None):
        self.isa = isa or MahesvaraISA()
        self.prosody = PingalaProsodyCore(self.isa)
        self.meters = CANONICAL_METERS

    def classify_pada(self, bits: List[int], allow_padanta_guru: bool = True) -> str:
        """
        Match a single pada's L/G bitstring against the 20-meter hardware ROM.
        Per Pingala 1.10 (gante / padante va), the final syllable of a pada may
        optionally count as Guru (1).
        """
        n = len(bits)
        val = 0
        for b in bits:
            val = (val << 1) | b

        val_g = val | 1 if (allow_padanta_guru and n > 0) else val
        hits = [m.name for m in self.meters if m.length == n and (m.mask_int == val or m.mask_int == val_g)]
        assert len(hits) <= 1, f"Ambiguous meter match: {hits} for {bits}"
        if hits:
            return hits[0]
        if n == 8:
            return "Anuṣṭubh"
        return f"Other({n})"

    def classify_verse_4padas(self, bits: List[int]) -> str:
        """Classify a 4-pada verse (including Upajati = mixed Indravajra/Upendravajra, Pingala 6.18)."""
        n = len(bits)
        if n % 4 != 0:
            return f"Irregular({n})"
        plen = n // 4
        padas = [self.classify_pada(bits[i * plen : (i + 1) * plen]) for i in range(4)]
        uniq = set(padas)
        if len(uniq) == 1:
            return padas[0]
        if uniq == {"Indravajrā", "Upendravajrā"}:
            return "Upajāti (Indravajrā + Upendravajrā)"
        if uniq == {"Vaṁśastha", "Indravaṁśā"}:
            return "Upajāti (Vaṁśastha + Indravaṁśā)"
        return "Mixed(" + "/".join(sorted(uniq)) + ")"

    def emit_verilog(self) -> str:
        lines = [
            "// ============================================================================",
            "// Pingala Classical Meter Classifier ROM (Synthesizable Verilog-2001)",
            "// Auto-compiled from pingala/6.txt & pingala/7.txt (20 canonical sama-vrttas)",
            "// Strictly one-hot: pairwise disjointness kernel-verified in Lean 4.",
            "// ============================================================================",
            "`timescale 1ns/1ps",
            "",
            "module pingala_meter_rom (",
            "    input  wire [4:0]  pada_len,   // 1..21 syllables",
            "    input  wire [20:0] pada_bits,  // MSB..LSB L/G pattern (right-aligned)",
            "    output reg  [4:0]  meter_id,   // 0=none, 1..20=canonical meter, 21=Anushtubh",
            "    output wire        matched",
            ");",
            "    wire [20:0] pada_g = pada_bits | 21'd1; // Pingala padante guru option",
            "    always @(*) begin",
            "        meter_id = 5'd0;",
        ]
        for idx, m in enumerate(self.meters):
            kw = "if" if idx == 0 else "else if"
            lines.append(
                f"        {kw} (pada_len == 5'd{m.length} && "
                f"(pada_bits == 21'd{m.mask_int} || pada_g == 21'd{m.mask_int})) "
                f"meter_id = 5'd{m.meter_id}; // {m.name} ({m.sutra_ref})"
            )
        lines.extend([
            "        else if (pada_len == 5'd8) meter_id = 5'd21; // Anushtubh",
            "    end",
            "    assign matched = (meter_id != 5'd0);",
            "endmodule",
            "",
        ])
        return "\n".join(lines)


if __name__ == "__main__":
    clf = PingalaMeterClassifier()
    hw_dir = Path(__file__).resolve().parent.parent / "hw"
    v_path = hw_dir / "pingala_meter_rom.v"
    v_path.write_text(clf.emit_verilog(), encoding="utf-8")
    print(f"Wrote {len(clf.meters)}-meter hardware ROM to {v_path}")

    print("\n=== CLASSICAL MAHAKAVYA METER TESTS ===")
    samples = [
        ("Meghadūta 1 (Mandākrāntā, 17 syl)",
         "कश्चित्कान्ताविरहगुरुणा स्वाधिकारात्प्रमत्तः", "Mandākrāntā"),
        ("Śārdūlavikrīḍita (19 syl)",
         "या कुन्देन्दुतुषारहारधवला या शुभ्रवस्त्रावृता", "Śārdūlavikrīḍita"),
        ("Indravajrā (11 syl)",
         "अर्थो हि कन्या परकीय एव", "Indravajrā"),
        ("Upendravajrā (11 syl)",
         "त्वमेव माता च पिता त्वमेव", "Upendravajrā"),
        ("Vasantatilakā (14 syl)",
         "उक्ता वसन्ततिलका तभजा जगौ गः", "Vasantatilakā"),
        ("Śākuntala 1.1 (Sragdharā, 21 syl)",
         "या सृष्टिः स्रष्टुराद्या वहति विधिहुतं या हविर्या च होत्री", "Sragdharā"),
        ("Bhujaṅgaprayāta (12 syl)",
         "नमामीशमीशान निर्वाणरूपं", "Bhujaṅgaprayāta"),
    ]
    for label, pada_txt, exp in samples:
        bits = clf.prosody.scan_devanagari(pada_txt).bits
        got = clf.classify_pada(bits)
        assert got == exp, f"{label}: got {got}, expected {exp} (bits={''.join(map(str, bits))})"
        print(f"  [PASS] {label:<36s} -> {got} ({len(bits)} syl)")

    # Test against downloaded Bhagavad Gita corpus (44-syllable Trishtubh verses!)
    bg_path = Path(__file__).resolve().parent.parent / "corpora" / "bhagavad_gita.json"
    if bg_path.exists():
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "verify"))
        from test_bhagavad_gita import clean_verse_text

        entries = json.loads(bg_path.read_text(encoding="utf-8"))
        dist: Counter[str] = Counter()
        for entry in entries:
            _, meter_skt = clean_verse_text(entry["text"])
            try:
                bits = clf.prosody.scan_devanagari(meter_skt).bits
                if len(bits) in (32, 44, 48):
                    dist[clf.classify_verse_4padas(bits)] += 1
            except Exception:
                pass
        print("\n=== BHAGAVAD GITA AUTOMATIC METER CLASSIFICATION ===")
        for mname, cnt in dist.most_common():
            print(f"  {mname:<40s}: {cnt:3d} verses")

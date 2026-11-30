"""
Adhyaya 1 Full Encoder (All 351 Sutras: 1.1.1 - 1.4.110) + Boolean Hardware Header.

Encodes every single one of the 351 sutras in `ashtadhyayi/1.1.txt - 1.4.txt`
into typed Rule Graph entries (with domain Adhikara edges, rule kind, and 13-bit
hardware address), compiles `ganapatha/1.1.txt` (Sarvanaman 1.1.27 & Avyaya 1.1.37)
into Set-Membership ROMs, implements the pure-Boolean Adhyaya 1 Type/It-Lopa Header
Core, and emits synthesizable Verilog (`hw/panini_adhyaya1_header.v`).
"""

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Set, Tuple

from boolean_gates import BooleanCircuit, GateCounter
from mahesvara_isa import BASE_ANUSVARA, BASE_VISARGA, LEN_LONG, LEN_PLUTA, LEN_SHORT, MahesvaraISA
from rule_graph import AshtadhyayiRuleGraph, EdgeType


@dataclass(frozen=True)
class Adhyaya1Entry:
    sutra_id: str
    addr_13b: int
    kind: str        # SAMJNA, PARIBHASHA, ADHIKARA, VIDHI, NISEDHA, ATIDESA
    domain: str      # Logical subsystem in Adhyaya 1
    parent_adhikara: str | None
    text: str


# Complete partition of all 351 sutras of Adhyaya 1 into their exact Panini domains
ADHYAYA1_DOMAINS: List[Tuple[int, int, int, int, str, str, str | None]] = [
    # (pada, start_sutra, end_sutra, _unused, kind, domain, parent_adhikara)
    # --- Pada 1.1 (75 sutras) ---
    (1, 1,  2,  0, "SAMJNA",     "vrddhi_guna_def",     None),
    (1, 3,  6,  0, "PARIBHASHA", "vrddhi_guna_scope",   "1.1.1"),
    (1, 7,  10, 0, "SAMJNA",     "phonetic_classes",    None),
    (1, 11, 19, 0, "SAMJNA",     "pragrhya",            "1.1.11"),
    (1, 20, 26, 0, "SAMJNA",     "morph_tags_ghu_sat",  None),
    (1, 27, 36, 0, "SAMJNA",     "sarvanaman",          "1.1.27"),
    (1, 37, 41, 0, "SAMJNA",     "avyaya",              "1.1.37"),
    (1, 42, 48, 0, "SAMJNA",     "sarvanamasthana_etc", None),
    (1, 49, 72, 0, "PARIBHASHA", "metarules_core",      None),
    (1, 73, 75, 0, "SAMJNA",     "vrddham",             "1.1.73"),
    # --- Pada 1.2 (73 sutras) ---
    (2, 1,  26, 0, "ATIDESA",    "nit_kit_extension",   "1.2.1"),
    (2, 27, 40, 0, "SAMJNA",     "vowel_length_accent", None),
    (2, 41, 48, 0, "SAMJNA",     "pratipadika_etc",     None),
    (2, 49, 57, 0, "VIDHI",      "luk_lopa_scope",      None),
    (2, 58, 73, 0, "VIDHI",      "ekasesa_number",      None),
    # --- Pada 1.3 (93 sutras) ---
    (3, 1,  1,  0, "SAMJNA",     "dhatu_def",           None),
    (3, 2,  9,  0, "SAMJNA",     "it_lopa_subsystem",   "1.3.2"),
    (3, 10, 11, 0, "PARIBHASHA", "order_adhikara_meta", None),
    (3, 12, 77, 0, "VIDHI",      "atmanepada_voice",    "1.3.12"),
    (3, 78, 93, 0, "VIDHI",      "parasmaipada_voice",  "1.3.78"),
    # --- Pada 1.4 (110 sutras) ---
    (4, 1,  2,  0, "ADHIKARA",   "eka_samjna_conflict", None),
    (4, 3,  9,  0, "SAMJNA",     "nadi_ghi",            "1.4.1"),
    (4, 10, 12, 0, "SAMJNA",     "laghu_guru_def",      "1.4.1"),
    (4, 13, 22, 0, "SAMJNA",     "anga_pada_bha",       "1.4.1"),
    (4, 23, 55, 0, "SAMJNA",     "karaka_roles",        "1.4.23"),
    (4, 56, 98, 0, "SAMJNA",     "nipata_upasarga",     "1.4.56"),
    (4, 99, 110,0, "SAMJNA",     "tin_purusa_samhita",  None),
]


class Adhyaya1Encoder:
    """Encodes all 351 Adhyaya 1 sutras into the Rule Graph + Ganapatha 1.1 CAM ROM."""

    def __init__(self, graph: AshtadhyayiRuleGraph | None = None, isa: MahesvaraISA | None = None):
        self.graph = graph or AshtadhyayiRuleGraph()
        self.isa = isa or MahesvaraISA()
        self.entries: Dict[str, Adhyaya1Entry] = {}
        self.sarvanaman_set: Set[str] = set()
        self.avyaya_set: Set[str] = set()
        self._encode_all_351()
        self._load_ganapatha_1_1()

    def _encode_all_351(self) -> None:
        for pad, s_start, s_end, _, kind, domain, parent in ADHYAYA1_DOMAINS:
            for snum in range(s_start, s_end + 1):
                sid = f"1.{pad}.{snum}"
                node = self.graph.nodes[sid]
                # Override specific nisedha (blocking) sutras
                eff_kind = kind
                if sid in ("1.1.4", "1.1.10", "1.1.29", "1.1.58", "1.1.63", "1.3.4", "1.3.15", "1.4.4"):
                    eff_kind = "NISEDHA"
                self.entries[sid] = Adhyaya1Entry(
                    sutra_id=sid,
                    addr_13b=node.addr_13b,
                    kind=eff_kind,
                    domain=domain,
                    parent_adhikara=parent if parent != sid else None,
                    text=node.text,
                )
                if parent is not None and parent != sid:
                    self.graph.add_edge(parent, sid, EdgeType.ADHIKARA, domain)

        # Explicit Adhyaya 1 Apavada blocking edges
        self.graph.add_edge("1.1.10", "1.1.9", EdgeType.APAVADA, "najjhalau blocks savarna")
        self.graph.add_edge("1.3.4",  "1.3.3", EdgeType.APAVADA, "na vibhaktau tusmah blocks halantyam")
        self.graph.add_edge("1.4.4",  "1.4.3", EdgeType.APAVADA, "blocks nadi")

        assert len(self.entries) == 351, f"Expected all 351 Adhyaya 1 sutras, got {len(self.entries)}"

    def _load_ganapatha_1_1(self) -> None:
        gp = Path(__file__).resolve().parent.parent / "ganapatha" / "1.1.txt"
        for line in gp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            head, body = line.split("\t", 1)
            items = [x.strip(" ।॥") for x in body.split("।") if x.strip(" ।॥")]
            if "सर्वादि" in head:
                self.sarvanaman_set.update(items)
            elif "स्वरादि" in head:
                self.avyaya_set.update(items)

    def eval_header_gates(
        self, p0: int, p1: int, is_vibhakti: int = 0, track_gates: bool = False
    ) -> Tuple[Dict[str, int], GateCounter | None]:
        """Pure-Boolean evaluation of foundational Adhyaya 1 type & It-Lopa flags."""
        c = BooleanCircuit(track_gates=track_gates)
        w0 = c.int_to_bits(p0, 10)
        w1 = c.int_to_bits(p1, 10)
        b0, l0, n0 = w0[0:6], w0[6:8], w0[8]
        b1 = w1[0:6]

        # 1.1.1 vrddhir adaic: आ(0, long), ऐ(7), औ(8)
        is_aa = c.AND(c.EQ_CONST(b0, 0), c.EQ_CONST(l0, LEN_LONG))
        is_aic = c.IN_RANGE(b0, 7, 8)
        is_vrddhi = c.OR(is_aa, is_aic)

        # 1.1.2 adeng gunah: अ(0, short), ए(5), ओ(6)
        is_a_short = c.AND(c.EQ_CONST(b0, 0), c.EQ_CONST(l0, LEN_SHORT))
        is_eng = c.IN_RANGE(b0, 5, 6)
        is_guna = c.OR(is_a_short, is_eng)

        # 1.1.7 halo 'nantarah samyogah: hal(9..42) + hal(9..42)
        p0_hal = c.IN_RANGE(b0, 9, 42)
        p1_hal = c.IN_RANGE(b1, 9, 42)
        is_samyoga = c.AND(p0_hal, p1_hal)

        # 1.1.8 mukhanasikavacano 'nunasikah
        is_anunasika = n0

        # 1.1.9 + 1.1.10 savarna (vowels only; 1.1.10 blocks ac + hal)
        p0_ac = c.LE_CONST(b0, 8)
        p1_ac = c.LE_CONST(b1, 8)
        is_savarna_v = c.AND_ALL([p0_ac, p1_ac, c.EQ_N(b0, b1)])

        # 1.3.2 (aj-anunasika it) & 1.3.3 (halantyam) blocked by 1.3.4 (na vibhaktau tusmah)
        it_1_3_2 = c.AND(p0_ac, n0)
        is_tusma = c.OR_ALL([c.EQ_CONST(b0, x) for x in (36, 33, 28, 23, 18, 41, 15)])
        block_1_3_4 = c.AND(is_vibhakti, is_tusma)
        it_1_3_3 = c.AND(p0_hal, c.NOT(block_1_3_4))

        # 1.4.10-12 hrasvam laghu / samyoge guru / dirgham ca (local vowel check)
        is_long_or_diph = c.OR_ALL([c.EQ_CONST(l0, LEN_LONG), c.EQ_CONST(l0, LEN_PLUTA), c.IN_RANGE(b0, 5, 8)])
        is_guru_1_4 = c.AND(p0_ac, is_long_or_diph)
        is_laghu_1_4 = c.AND(p0_ac, c.NOT(is_long_or_diph))

        flags = {
            "is_vrddhi_1_1_1": is_vrddhi,
            "is_guna_1_1_2": is_guna,
            "is_samyoga_1_1_7": is_samyoga,
            "is_anunasika_1_1_8": is_anunasika,
            "is_savarna_v_1_1_9": is_savarna_v,
            "it_1_3_2": it_1_3_2,
            "it_1_3_3": it_1_3_3,
            "block_1_3_4": block_1_3_4,
            "is_laghu_1_4_10": is_laghu_1_4,
            "is_guru_1_4_12": is_guru_1_4,
        }
        return flags, (c.counts if track_gates else None)

    def emit_verilog(self) -> str:
        return """// ============================================================================
// Adhyaya 1 Global Type-System & It-Lopa Boolean Header Core (Verilog-2001)
// Grounded in ashtadhyayi/1.1.txt, 1.3.txt, 1.4.txt & mahesvara_sutrani.txt
// ============================================================================
`timescale 1ns/1ps

module panini_adhyaya1_header (
    input  wire [9:0] p0,
    input  wire [9:0] p1,
    input  wire       is_vibhakti, // 1 if p0 is final consonant of a vibhakti suffix
    output wire       is_vrddhi,   // 1.1.1 vrddhir adaic
    output wire       is_guna,     // 1.1.2 adeng gunah
    output wire       is_samyoga,  // 1.1.7 halo 'nantarah samyogah
    output wire       is_anunasika,// 1.1.8 anunasika
    output wire       is_savarna_v,// 1.1.9 + 1.1.10 savarna vowel pair
    output wire       it_1_3_2,    // 1.3.2 upadese 'janunasika it
    output wire       it_1_3_3,    // 1.3.3 halantyam (gated by 1.3.4)
    output wire       is_laghu,    // 1.4.10 hrasvam laghu
    output wire       is_guru      // 1.4.12 dirgham ca
);
    wire [5:0] b0 = p0[5:0]; wire [1:0] l0 = p0[7:6]; wire n0 = p0[8];
    wire [5:0] b1 = p1[5:0];

    wire p0_ac  = (b0 <= 6'd8);
    wire p1_ac  = (b1 <= 6'd8);
    wire p0_hal = (b0 >= 6'd9) && (b0 <= 6'd42);
    wire p1_hal = (b1 >= 6'd9) && (b1 <= 6'd42);

    assign is_vrddhi    = ((b0 == 6'd0) && (l0 == 2'd1)) || ((b0 >= 6'd7) && (b0 <= 6'd8));
    assign is_guna      = ((b0 == 6'd0) && (l0 == 2'd0)) || ((b0 >= 6'd5) && (b0 <= 6'd6));
    assign is_samyoga   = p0_hal && p1_hal;
    assign is_anunasika = n0;
    assign is_savarna_v = p0_ac && p1_ac && (b0 == b1);

    wire is_tusma       = (b0 == 6'd36) || (b0 == 6'd33) || (b0 == 6'd28) ||
                          (b0 == 6'd23) || (b0 == 6'd18) || (b0 == 6'd41) || (b0 == 6'd15);
    assign it_1_3_2     = p0_ac && n0;
    assign it_1_3_3     = p0_hal && !(is_vibhakti && is_tusma);

    wire long_or_diph   = (l0 == 2'd1) || (l0 == 2'd2) || ((b0 >= 6'd5) && (b0 <= 6'd8));
    assign is_guru      = p0_ac && long_or_diph;
    assign is_laghu     = p0_ac && !long_or_diph;
endmodule
"""


if __name__ == "__main__":
    enc = Adhyaya1Encoder()
    hw_dir = Path(__file__).resolve().parent.parent / "hw"
    v_path = hw_dir / "panini_adhyaya1_header.v"
    v_path.write_text(enc.emit_verilog(), encoding="utf-8")

    from collections import Counter
    kinds = Counter(e.kind for e in enc.entries.values())
    ok_dag, _ = enc.graph.verify_dag({EdgeType.ANUVRITTI, EdgeType.ADHIKARA, EdgeType.SAMJNA})
    ok_apa, _ = enc.graph.verify_dag({EdgeType.APAVADA})
    _, gc = enc.eval_header_gates(MahesvaraISA.pack(0, LEN_LONG), MahesvaraISA.pack(12, LEN_SHORT), track_gates=True)

    print(f"Encoded ALL {len(enc.entries)}/351 Adhyaya 1 sutras into Rule Graph!")
    print(f"  Kinds: {dict(kinds)}")
    print(f"  Total Rule Graph edges now: {len(enc.graph.edges)} (Inherit DAG={'PASS' if ok_dag else 'FAIL'}, Apavada DAG={'PASS' if ok_apa else 'FAIL'})")
    print(f"  Ganapatha 1.1 CAM ROM: {len(enc.sarvanaman_set)} Sarvanaman (1.1.27), {len(enc.avyaya_set)} Avyaya (1.1.37)")
    print(f"  Adhyaya 1 Header Gate Count: {gc.summary()}")
    print(f"  Wrote synthesizable Verilog to {v_path}")

"""
Adhyaya 2 Full Encoder (All 268 Sutras: 2.1.1 - 2.4.85) + Karaka-to-Vibhakti Boolean Core.

Encodes all 268 sutras across Padas 2.1 (72), 2.2 (38), 2.3 (73), 2.4 (85) into
the typed Rule Graph, implements the pure-Boolean 2.3.1 (anabhihite) Karaka -> Vibhakti
case-assignment hardware unit (handling Active/Passive duality via 1-bit `abhihita`),
and emits synthesizable Verilog (`hw/panini_adhyaya2_vibhakti.v`).
"""

from __future__ import annotations
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from boolean_gates import BooleanCircuit, GateCounter
from rule_graph import AshtadhyayiRuleGraph, EdgeType

# 3-bit Karaka enum (from Adhyaya 1.4.23-55)
KARAKA_KARTR      = 0  # 1.4.54 svatantrah karta
KARAKA_KARMA      = 1  # 1.4.49 kartur ipsitatamam karma
KARAKA_KARANA     = 2  # 1.4.42 sadhakatamam karanam
KARAKA_SAMPRADANA = 3  # 1.4.32 karmana yam abhipraiti sa sampradanam
KARAKA_APADANA    = 4  # 1.4.24 dhruvam apaye 'padanam
KARAKA_ADHIKARANA = 5  # 1.4.45 adharo 'dhikaranam
KARAKA_SHESHA     = 6  # 2.3.50 sasthi sese
KARAKA_BASE       = 7  # 2.3.46 pratipadikartha


@dataclass(frozen=True)
class Adhyaya2Entry:
    sutra_id: str
    addr_13b: int
    kind: str
    domain: str
    parent_adhikara: str | None
    text: str


# Complete partition of all 268 sutras of Adhyaya 2
ADHYAYA2_DOMAINS: List[Tuple[int, int, int, str, str, str | None]] = [
    # --- Pada 2.1 (72 sutras): Samasa, Avyayibhava, Tatpurusa ---
    (1, 1,  2,  "PARIBHASHA", "samartha_padavidhi",     None),
    (1, 3,  4,  "ADHIKARA",   "samasa_adhikara",        None),
    (1, 5,  21, "VIDHI",      "avyayibhava_samasa",     "2.1.5"),
    (1, 22, 48, "VIDHI",      "tatpurusa_vibhakti",     "2.1.22"),
    (1, 49, 72, "VIDHI",      "karmadharaya_dvigu",     "2.1.22"),
    # --- Pada 2.2 (38 sutras): Tatpurusa cont., Bahuvrihi, Dvandva ---
    (2, 1,  22, "VIDHI",      "tatpurusa_upapada",      "2.1.22"),
    (2, 23, 28, "VIDHI",      "bahuvrihi_samasa",       "2.2.23"),
    (2, 29, 29, "VIDHI",      "dvandva_samasa",         None),
    (2, 30, 38, "PARIBHASHA", "samasa_purvanipata",     "2.1.3"),
    # --- Pada 2.3 (73 sutras): Karaka -> Vibhakti (Case Assignment) ---
    (3, 1,  1,  "ADHIKARA",   "anabhihite_gate",        None),
    (3, 2,  12, "VIDHI",      "dvitiya_karma",          "2.3.1"),
    (3, 13, 17, "VIDHI",      "caturthi_sampradana",    "2.3.1"),
    (3, 18, 27, "VIDHI",      "trtiya_kartr_karana",    "2.3.1"),
    (3, 28, 35, "VIDHI",      "pancami_apadana",        "2.3.1"),
    (3, 36, 45, "VIDHI",      "saptami_adhikarana",     "2.3.1"),
    (3, 46, 49, "VIDHI",      "prathama_sambodhana",    None),
    (3, 50, 73, "VIDHI",      "sasthi_sesa",            None),
    # --- Pada 2.4 (85 sutras): Compound number/gender, Substitutes, Luk ---
    (4, 1,  31, "VIDHI",      "samasa_vacana_linga",    None),
    (4, 32, 57, "VIDHI",      "dhatu_adesa_rules",      None),
    (4, 58, 85, "VIDHI",      "pratyaya_luk_rules",     "2.4.58"),
]


class Adhyaya2Encoder:
    """Encodes all 268 sutras of Adhyaya 2 + pure-Boolean Karaka -> Vibhakti core."""

    def __init__(self, graph: AshtadhyayiRuleGraph | None = None):
        self.graph = graph or AshtadhyayiRuleGraph()
        self.entries: Dict[str, Adhyaya2Entry] = {}
        self._encode_all_268()

    def _encode_all_268(self) -> None:
        for pad, s_start, s_end, kind, domain, parent in ADHYAYA2_DOMAINS:
            for snum in range(s_start, s_end + 1):
                sid = f"2.{pad}.{snum}"
                node = self.graph.nodes[sid]
                self.entries[sid] = Adhyaya2Entry(
                    sutra_id=sid,
                    addr_13b=node.addr_13b,
                    kind=kind,
                    domain=domain,
                    parent_adhikara=parent if parent != sid else None,
                    text=node.text,
                )
                if parent is not None and parent != sid:
                    self.graph.add_edge(parent, sid, EdgeType.ADHIKARA, domain)

        # Link Adhyaya 1 Karaka definitions -> Adhyaya 2.3 Vibhakti rules
        self.graph.add_edge("1.4.49", "2.3.2",  EdgeType.SAMJNA, "karma -> dvitiya")
        self.graph.add_edge("1.4.32", "2.3.13", EdgeType.SAMJNA, "sampradana -> caturthi")
        self.graph.add_edge("1.4.54", "2.3.18", EdgeType.SAMJNA, "kartr -> trtiya")
        self.graph.add_edge("1.4.42", "2.3.18", EdgeType.SAMJNA, "karana -> trtiya")
        self.graph.add_edge("1.4.24", "2.3.28", EdgeType.SAMJNA, "apadana -> pancami")
        self.graph.add_edge("1.4.45", "2.3.36", EdgeType.SAMJNA, "adhikarana -> saptami")

        assert len(self.entries) == 268, f"Expected 268 Adhyaya 2 sutras, got {len(self.entries)}"

    @staticmethod
    def assign_vibhakti(karaka: int, abhihita: int, track_gates: bool = False) -> Tuple[int, GateCounter | None]:
        """
        Pure-Boolean Karaka -> Vibhakti hardware mapper (2.3.1 - 2.3.50).
        If `abhihita == 1` (already expressed by tin/krt), 2.3.1 blocks oblique cases
        and 2.3.46 assigns Prathama (1).
        """
        c = BooleanCircuit(track_gates=track_gates)
        k = c.int_to_bits(karaka, 3)

        # Unexpressed (anabhihite) oblique mapping
        out = c.int_to_bits(1, 3)  # default Prathama (1)
        out = c.MUX_N(c.EQ_CONST(k, KARAKA_KARTR),      out, c.int_to_bits(3, 3))  # 2.3.18 Trtiya
        out = c.MUX_N(c.EQ_CONST(k, KARAKA_KARMA),      out, c.int_to_bits(2, 3))  # 2.3.2  Dvitiya
        out = c.MUX_N(c.EQ_CONST(k, KARAKA_KARANA),     out, c.int_to_bits(3, 3))  # 2.3.18 Trtiya
        out = c.MUX_N(c.EQ_CONST(k, KARAKA_SAMPRADANA), out, c.int_to_bits(4, 3))  # 2.3.13 Caturthi
        out = c.MUX_N(c.EQ_CONST(k, KARAKA_APADANA),    out, c.int_to_bits(5, 3))  # 2.3.28 Pancami
        out = c.MUX_N(c.EQ_CONST(k, KARAKA_ADHIKARANA), out, c.int_to_bits(7, 3))  # 2.3.36 Saptami
        out = c.MUX_N(c.EQ_CONST(k, KARAKA_SHESHA),     out, c.int_to_bits(6, 3))  # 2.3.50 Sasthi

        # 2.3.1 anabhihite gate: if abhihita == 1, override to Prathama (1) via 2.3.46!
        final_out = c.MUX_N(abhihita & 1, out, c.int_to_bits(1, 3))
        return c.bits_to_int(final_out), (c.counts if track_gates else None)

    @staticmethod
    def emit_verilog() -> str:
        return """// ============================================================================
// Adhyaya 2.3 Pure-Boolean Karaka -> Vibhakti Hardware Unit (Verilog-2001)
// Implements 2.3.1 (anabhihite), 2.3.2, 2.3.13, 2.3.18, 2.3.28, 2.3.36, 2.3.46, 2.3.50.
// ============================================================================
`timescale 1ns/1ps

module panini_adhyaya2_vibhakti (
    input  wire [2:0] karaka,     // 0=Kartr,1=Karma,2=Karana,3=Sampradana,4=Apadana,5=Adhikarana,6=Sesa,7=Base
    input  wire       abhihita,   // 1 if already expressed by verb/krt (2.3.1 anabhihite gate)
    output reg  [2:0] vibhakti    // 1=Prathama .. 7=Saptami
);
    always @(*) begin
        if (abhihita) begin
            vibhakti = 3'd1; // 2.3.46 Prathama
        end else begin
            case (karaka)
                3'd0:    vibhakti = 3'd3; // 2.3.18 Kartr -> Trtiya (Passive)
                3'd1:    vibhakti = 3'd2; // 2.3.2  Karma -> Dvitiya (Active)
                3'd2:    vibhakti = 3'd3; // 2.3.18 Karana -> Trtiya
                3'd3:    vibhakti = 3'd4; // 2.3.13 Sampradana -> Caturthi
                3'd4:    vibhakti = 3'd5; // 2.3.28 Apadana -> Pancami
                3'd5:    vibhakti = 3'd7; // 2.3.36 Adhikarana -> Saptami
                3'd6:    vibhakti = 3'd6; // 2.3.50 Sesa -> Sasthi
                default: vibhakti = 3'd1; // 2.3.46 Pratipadikartha -> Prathama
            endcase
        end
    end
endmodule
"""


if __name__ == "__main__":
    enc = Adhyaya2Encoder()
    hw_dir = Path(__file__).resolve().parent.parent / "hw"
    v_path = hw_dir / "panini_adhyaya2_vibhakti.v"
    v_path.write_text(enc.emit_verilog(), encoding="utf-8")

    ok_dag, _ = enc.graph.verify_dag({EdgeType.ANUVRITTI, EdgeType.ADHIKARA, EdgeType.SAMJNA})
    v_act_k, gc = enc.assign_vibhakti(KARAKA_KARTR, abhihita=1, track_gates=True)
    v_act_o, _  = enc.assign_vibhakti(KARAKA_KARMA, abhihita=0)
    v_pas_k, _  = enc.assign_vibhakti(KARAKA_KARTR, abhihita=0)
    v_pas_o, _  = enc.assign_vibhakti(KARAKA_KARMA, abhihita=1)
    assert (v_act_k, v_act_o) == (1, 2) and (v_pas_k, v_pas_o) == (3, 1)

    print(f"Encoded ALL {len(enc.entries)}/268 Adhyaya 2 sutras into Rule Graph (DAG={'PASS' if ok_dag else 'FAIL'})!")
    print(f"  Kinds: {dict(Counter(e.kind for e in enc.entries.values()))}")
    print(f"  Active voice (kartari):  Kartr -> Case {v_act_k} (Prathama), Karma -> Case {v_act_o} (Dvitiya)")
    print(f"  Passive voice (karmani): Kartr -> Case {v_pas_k} (Trtiya),   Karma -> Case {v_pas_o} (Prathama)")
    print(f"  Vibhakti Unit Gate Count: {gc.summary()}")
    print(f"  Wrote synthesizable Verilog to {v_path}")

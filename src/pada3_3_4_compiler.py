"""
Padas 3.3 (176 sutras) & 3.4 (117 sutras) Full Encoder + Boolean Hardware Core.

Completes Adhyaya 3 (all 631 sutras):
  - Pada 3.3: Unadi (3.3.1), Future Lrt/Lut (3.3.13/15), Ghan/Ktin/Lyut action nouns,
              Moods Lrn/Vidhi-Lin/Lot/Asir-Lin (3.3.139-176)
  - Pada 3.4: Ktva/Namul, 18-Tin Matrix (3.4.78), Lakara ending mutations,
              Sarvadhatuka (3.4.113) vs Ardhadhatuka (3.4.114) Boolean partition
"""

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from boolean_gates import BooleanCircuit, GateCounter
from rule_graph import AshtadhyayiRuleGraph, EdgeType


@dataclass(frozen=True)
class PadaEntry:
    sutra_id: str
    addr_13b: int
    kind: str
    domain: str
    parent_adhikara: str | None
    text: str


PADA3_3_DOMAINS: List[Tuple[int, int, str, str, str | None]] = [
    (1,   2,   "VIDHI",  "unadi_bahulam",          "3.1.91"),
    (3,   15,  "VIDHI",  "bhavisyat_lrt_lut_tumun","3.3.3"),
    (16,  93,  "VIDHI",  "bhava_ghañ_ap_krt",      "3.3.18"),
    (94,  112, "VIDHI",  "striyam_ktin_krt",       "3.3.94"),
    (113, 130, "VIDHI",  "lyut_krtya_karaka_krt",  "3.1.91"),
    (131, 176, "VIDHI",  "moods_lrn_lin_lot",      "3.3.131"),
]

PADA3_4_DOMAINS: List[Tuple[int, int, str, str, str | None]] = [
    (1,   66,  "VIDHI",  "ktva_namul_dhatusambandha", "3.1.91"),
    (67,  76,  "VIDHI",  "kartari_krt_karaka",        "3.4.67"),
    (77,  78,  "ADHIKARA", "lasya_18_tin_matrix",     "3.4.77"),
    (79,  112, "VIDHI",  "lakara_tin_mutations",      "3.4.77"),
    (113, 117, "SAMJNA", "sarvadhatuka_ardhadhatuka", None),
]


class Pada3_3_4Encoder:
    """Encodes all 293 sutras of Padas 3.3 & 3.4 + 18-Tin & Sarvadhatuka Boolean Core."""

    def __init__(self, graph: AshtadhyayiRuleGraph | None = None):
        self.graph = graph or AshtadhyayiRuleGraph()
        self.entries: Dict[str, PadaEntry] = {}
        self._encode()

    def _encode(self) -> None:
        for pad, doms in ((3, PADA3_3_DOMAINS), (4, PADA3_4_DOMAINS)):
            for s_start, s_end, kind, domain, parent in doms:
                for snum in range(s_start, s_end + 1):
                    sid = f"3.{pad}.{snum}"
                    node = self.graph.nodes[sid]
                    self.entries[sid] = PadaEntry(
                        sutra_id=sid,
                        addr_13b=node.addr_13b,
                        kind=kind,
                        domain=domain,
                        parent_adhikara=parent if parent != sid else None,
                        text=node.text,
                    )
                    if parent is not None and parent != sid:
                        self.graph.add_edge(parent, sid, EdgeType.ADHIKARA, domain)

        # Apavada: 3.3.15 (anadyatane lut) blocks 3.3.13 (lrt sese ca)
        self.graph.add_edge("3.3.15", "3.3.13", EdgeType.APAVADA, "anadyatane lut blocks lrt")
        # 3.4.113 (sarvadhatuka) blocks 3.4.114 (ardhadhatuka sese)
        self.graph.add_edge("3.4.113", "3.4.114", EdgeType.APAVADA, "tin-sit blocks ardhadhatuka")

        assert len(self.entries) == 293, f"Expected 293 sutras in 3.3+3.4, got {len(self.entries)}"

    @staticmethod
    def eval_sarvadhatuka(is_tin: int, is_sit: int, track_gates: bool = False) -> Tuple[int, int, GateCounter | None]:
        """3.4.113 tinsit sarvadhatukam / 3.4.114 ardhadhatukam sesah."""
        c = BooleanCircuit(track_gates=track_gates)
        is_sarva = c.OR(is_tin & 1, is_sit & 1)
        is_ardha = c.NOT(is_sarva)
        return is_sarva, is_ardha, (c.counts if track_gates else None)

    @staticmethod
    def emit_verilog() -> str:
        return """// ============================================================================
// Padas 3.3 & 3.4 Boolean Hardware Unit (18-Tin, Krt Lyap/Tuk & Abhyasa Mapper)
// Grounded in ashtadhyayi/3.4.txt (3.4.21/78/113-114), 6.1.71, 7.1.37, 7.4.62, 8.4.54
// ============================================================================
`timescale 1ns/1ps

module panini_pada3_3_4_core (
    input  wire       voice,         // 0=Parasmaipada, 1=Atmanepada
    input  wire [1:0] purusa,        // 0=Prathama, 1=Madhyama, 2=Uttama
    input  wire [1:0] vacana,        // 0=Eka, 1=Dvi, 2=Bahu
    input  wire       is_tin,        // 1 if suffix is one of the 18 tin endings
    input  wire       is_sit,        // 1 if suffix has it-marker 'ś'
    input  wire       req_gerund,    // 1 if absolutive requested (3.4.21 pūrvakāle)
    input  wire       has_upasarga,  // 1 if root has preverb (7.1.37 samāse 'nañpūrve)
    input  wire [5:0] root_end_base, // 6-bit Mahesvara base of root-final phoneme
    input  wire [1:0] root_end_len,  // 2-bit vowel length (0=short)
    input  wire [5:0] abhyasa_in,    // 6-bit initial root consonant for Liṭ/San reduplication
    output wire [4:0] tin_slot_id,   // 0..17 exact slot in 3.4.78 matrix
    output wire       is_sarvadhatuka, // 3.4.113
    output wire       is_ardhadhatuka, // 3.4.114
    output wire       win_ktva,      // 3.4.21 ktvā (blocked by 7.1.37)
    output wire       win_lyap,      // 7.1.37 lyap APAVADA
    output wire       insert_tuk,    // 6.1.71 hrasvasya piti kṛti tuk (प्रकृत्य vs प्रस्थाय)
    output reg  [5:0] abhyasa_out    // 7.4.62 kuhoś cuḥ + 8.4.54 abhyāse car ca
);
    assign tin_slot_id     = (voice ? 5'd9 : 5'd0) + ({3'd0, purusa} * 5'd3) + {3'd0, vacana};
    assign is_sarvadhatuka = is_tin | is_sit;
    assign is_ardhadhatuka = ~is_sarvadhatuka;

    // 7.1.37 samase 'nanpurve ktvo lyap APAVADA-blocks 3.4.21 ktva
    assign win_lyap   = req_gerund && has_upasarga;
    assign win_ktva   = req_gerund && !win_lyap;
    assign insert_tuk = win_lyap && (root_end_base <= 6'd8) && (root_end_len == 2'd0);

    // Pure combinational Abhyasa consonant reducer (7.4.62 + 8.4.54)
    always @(*) begin
        case (abhyasa_in)
            6'd37, 6'd29, 6'd34, 6'd31: abhyasa_out = 6'd34; // क,ख,च,छ -> च
            6'd26, 6'd21, 6'd9,  6'd24, 6'd19: abhyasa_out = 6'd24; // ग,घ,ह,ज,झ -> ज
            6'd35, 6'd32: abhyasa_out = 6'd35; // ट,ठ -> ट
            6'd27, 6'd22: abhyasa_out = 6'd27; // ड,ढ -> ड
            6'd36, 6'd33: abhyasa_out = 6'd36; // त,थ -> त
            6'd28, 6'd23: abhyasa_out = 6'd28; // द,ध -> द
            6'd38, 6'd30: abhyasa_out = 6'd38; // प,फ -> प
            6'd25, 6'd20: abhyasa_out = 6'd25; // ब,भ -> ब
            default:      abhyasa_out = abhyasa_in;
        endcase
    end
endmodule
"""


if __name__ == "__main__":
    enc = Pada3_3_4Encoder()
    hw_dir = Path(__file__).resolve().parent.parent / "hw"
    v_path = hw_dir / "panini_pada3_3_4_core.v"
    v_path.write_text(enc.emit_verilog(), encoding="utf-8")
    ok_inh, _ = enc.graph.verify_dag({EdgeType.ANUVRITTI, EdgeType.ADHIKARA, EdgeType.SAMJNA})
    ok_apa, _ = enc.graph.verify_dag({EdgeType.APAVADA})
    assert ok_inh and ok_apa
    print(f"Encoded ALL {len(enc.entries)}/293 sutras of Padas 3.3 & 3.4 (Adhyaya 3 100% DONE, DAG=PASS)!")
    print(f"  Wrote synthesizable Verilog to {v_path}")
